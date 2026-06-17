import pygame
import sys
import time
import random
import os
from datetime import datetime
from collections import deque
from queue import PriorityQueue

pygame.init()

# =========================
# WAREHOUSE DELIVERY ROBOT AI
# =========================
WINDOW_WIDTH = 1120
GRID_SIZE = 660
UI_HEIGHT = 190
ROWS = 30
CELL_SIZE = GRID_SIZE // ROWS
GRID_OFFSET_X = 20
GRID_OFFSET_Y = 20
PANEL_X = GRID_OFFSET_X + GRID_SIZE + 20
PANEL_W = WINDOW_WIDTH - PANEL_X - 20
WIN = pygame.display.set_mode((WINDOW_WIDTH, GRID_SIZE + 40))
pygame.display.set_caption("Robot giao hàng trong kho - A*, BFS, Dijkstra")

# Font Segoe UI hỗ trợ tiếng Việt tốt trên Windows
FONT = pygame.font.SysFont("Segoe UI", 24, bold=True)
MID_FONT = pygame.font.SysFont("Segoe UI", 18, bold=True)
SMALL_FONT = pygame.font.SysFont("Segoe UI", 15)
TINY_FONT = pygame.font.SysFont("Segoe UI", 13)
BUTTON_FONT = pygame.font.SysFont("Segoe UI", 14, bold=True)


def color(hex_code):
    return pygame.Color(hex_code)

# =========================
# COLORS
# =========================
BG = color("#0F172A")
PANEL = color("#111827")
PANEL_2 = color("#1F2937")
WHITE = color("#F8FAFC")
MUTED = color("#CBD5E1")
GRID_LINE = color("#334155")
FLOOR = color("#E5E7EB")
SHELF = color("#4B5563")
SHELF_EDGE = color("#111827")
ROBOT = color("#10B981")
ORDER = color("#EF4444")
OPEN = color("#F59E0B")
CLOSED = color("#38BDF8")
PATH = color("#A855F7")
BUTTON = color("#374151")
BUTTON_ACTIVE = color("#0EA5E9")
BUTTON_RUN = color("#16A34A")
BUTTON_DANGER = color("#DC2626")
YELLOW = color("#FACC15")
CYAN = color("#22D3EE")

ROBOT_SPEED_MPS = 1.2
METERS_PER_CELL = 1
ANIMATION_DELAY = 0.002


class Spot:
    def __init__(self, row, col, cell_size, total_rows):
        self.row = row
        self.col = col
        self.x = GRID_OFFSET_X + col * cell_size
        self.y = GRID_OFFSET_Y + row * cell_size
        self.kind = "floor"  # floor, shelf, robot, order, open, closed, path
        self.neighbors = []
        self.width = cell_size
        self.total_rows = total_rows

    def get_pos(self):
        return self.row, self.col

    def is_barrier(self):
        return self.kind == "shelf"

    def reset(self):
        self.kind = "floor"

    def make_start(self):
        self.kind = "robot"

    def make_end(self):
        self.kind = "order"

    def make_barrier(self):
        self.kind = "shelf"

    def make_open(self):
        if self.kind == "floor":
            self.kind = "open"

    def make_closed(self):
        if self.kind not in ("robot", "order"):
            self.kind = "closed"

    def make_path(self):
        if self.kind not in ("robot", "order"):
            self.kind = "path"

    def draw(self, win):
        rect = pygame.Rect(self.x, self.y, self.width, self.width)
        if self.kind == "floor":
            pygame.draw.rect(win, FLOOR, rect)
        elif self.kind == "shelf":
            pygame.draw.rect(win, SHELF, rect)
            pygame.draw.rect(win, SHELF_EDGE, rect, 1)
            # shelf stripe
            pygame.draw.line(win, color("#9CA3AF"), (self.x + 3, self.y + 4), (self.x + self.width - 3, self.y + 4), 1)
        elif self.kind == "open":
            pygame.draw.rect(win, OPEN, rect)
        elif self.kind == "closed":
            pygame.draw.rect(win, CLOSED, rect)
        elif self.kind == "path":
            pygame.draw.rect(win, PATH, rect)
        elif self.kind == "robot":
            pygame.draw.rect(win, FLOOR, rect)
            cx = self.x + self.width // 2
            cy = self.y + self.width // 2
            pygame.draw.circle(win, ROBOT, (cx, cy), self.width // 2 - 2)
            pygame.draw.circle(win, WHITE, (cx - 4, cy - 3), 2)
            pygame.draw.circle(win, WHITE, (cx + 4, cy - 3), 2)
            pygame.draw.rect(win, color("#047857"), (cx - 6, cy + 3, 12, 3), border_radius=2)
        elif self.kind == "order":
            pygame.draw.rect(win, FLOOR, rect)
            box = pygame.Rect(self.x + 4, self.y + 4, self.width - 8, self.width - 8)
            pygame.draw.rect(win, ORDER, box, border_radius=4)
            pygame.draw.line(win, color("#FDE68A"), (box.left + 2, box.top + 5), (box.right - 2, box.top + 5), 2)

    def update_neighbors(self, grid):
        self.neighbors = []
        directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        for dr, dc in directions:
            nr, nc = self.row + dr, self.col + dc
            if 0 <= nr < self.total_rows and 0 <= nc < self.total_rows:
                neighbor = grid[nr][nc]
                if not neighbor.is_barrier():
                    self.neighbors.append(neighbor)


def heuristic(p1, p2):
    return abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])


def make_grid(rows, grid_size):
    return [[Spot(i, j, grid_size // rows, rows) for j in range(rows)] for i in range(rows)]


def draw_grid_lines(win, rows, grid_size):
    for i in range(rows + 1):
        y = GRID_OFFSET_Y + i * CELL_SIZE
        x = GRID_OFFSET_X + i * CELL_SIZE
        pygame.draw.line(win, GRID_LINE, (GRID_OFFSET_X, y), (GRID_OFFSET_X + grid_size, y), 1)
        pygame.draw.line(win, GRID_LINE, (x, GRID_OFFSET_Y), (x, GRID_OFFSET_Y + grid_size), 1)


def update_all_neighbors(grid):
    for row in grid:
        for spot in row:
            spot.update_neighbors(grid)


def clear_search_visuals(grid, start, end):
    for row in grid:
        for spot in row:
            if spot.kind in ("open", "closed", "path"):
                spot.reset()
    if start:
        start.make_start()
    if end:
        end.make_end()


def apply_warehouse_layout(grid, start=None, end=None):
    # Clear everything except optional start/end, then build shelf blocks with aisles
    for row in grid:
        for spot in row:
            spot.reset()

    # outer walls / safety boundary
    for i in range(ROWS):
        grid[0][i].make_barrier()
        grid[ROWS - 1][i].make_barrier()
        grid[i][0].make_barrier()
        grid[i][ROWS - 1].make_barrier()

    # shelf blocks: long warehouse racks, with vertical/horizontal aisles
    shelf_cols = [(3, 5), (8, 10), (13, 15), (18, 20), (23, 25)]
    for c1, c2 in shelf_cols:
        for r in range(3, 27):
            if r in (8, 15, 22):
                continue  # cross aisles
            for c in range(c1, c2 + 1):
                grid[r][c].make_barrier()

    # open receiving/shipping zone
    for r in range(24, 29):
        for c in range(1, 8):
            grid[r][c].reset()

    # random small blocked pallets
    for _ in range(18):
        r = random.randint(2, ROWS - 3)
        c = random.randint(2, ROWS - 3)
        if grid[r][c].kind == "floor":
            grid[r][c].make_barrier()

    if start and not start.is_barrier():
        start.make_start()
    if end and not end.is_barrier():
        end.make_end()


def random_free_spot(grid):
    free = [spot for row in grid for spot in row if spot.kind == "floor"]
    return random.choice(free) if free else None


def get_buttons():
    x = PANEL_X + 18
    y = 165
    gap_x = 10
    gap_y = 10
    h = 34
    col_w = 112
    specs = [
        [("A*", "ASTAR", col_w), ("BFS", "BFS", col_w), ("DIJKSTRA", "DIJKSTRA", 130)],
        [("CHẠY", "RUN", 112), ("SO SÁNH", "COMPARE", 130)],
        [("ĐỔI MAP", "WAREHOUSE", 112), ("ĐỔI ĐƠN", "RANDOM_ORDER", 130)],
        [("ĐỔI ROBOT", "RANDOM_ROBOT", 112), ("XÓA VẾT", "CLEAR", 130)],
        [("RESET", "RESET", 112), ("LƯU ẢNH", "SAVE", 130)],
    ]
    buttons = []
    for row in specs:
        cur_x = x
        for label, action, w in row:
            buttons.append({"label": label, "action": action, "rect": pygame.Rect(cur_x, y, w, h)})
            cur_x += w + gap_x
        y += h + gap_y
    return buttons

def draw_button(win, button, algorithm_name):
    action = button["action"]
    active = ((algorithm_name == "A*" and action == "ASTAR") or
              (algorithm_name == "BFS" and action == "BFS") or
              (algorithm_name == "Dijkstra" and action == "DIJKSTRA"))
    if action == "RUN":
        c = BUTTON_RUN
    elif action in ("RESET",):
        c = BUTTON_DANGER
    elif active:
        c = BUTTON_ACTIVE
    else:
        c = BUTTON
    pygame.draw.rect(win, c, button["rect"], border_radius=8)
    pygame.draw.rect(win, color("#94A3B8"), button["rect"], 1, border_radius=8)
    text = BUTTON_FONT.render(button["label"], True, WHITE)
    win.blit(text, text.get_rect(center=button["rect"].center))


def get_button_action(pos):
    for b in get_buttons():
        if b["rect"].collidepoint(pos):
            return b["action"]
    return None


def draw_legend_item(win, y, label, c, kind=None):
    rect = pygame.Rect(PANEL_X + 18, y, 18, 18)
    pygame.draw.rect(win, c, rect, border_radius=4)
    pygame.draw.rect(win, color("#94A3B8"), rect, 1, border_radius=4)
    text = SMALL_FONT.render(label, True, MUTED)
    win.blit(text, (PANEL_X + 46, y - 2))


def draw_panel(win, message, algorithm_name, stats_text, compare_text):
    pygame.draw.rect(win, PANEL, (PANEL_X, GRID_OFFSET_Y, PANEL_W, GRID_SIZE))
    pygame.draw.rect(win, color("#334155"), (PANEL_X, GRID_OFFSET_Y, PANEL_W, GRID_SIZE), 2, border_radius=14)

    win.blit(FONT.render("Robot giao hàng trong kho", True, WHITE), (PANEL_X + 18, 32))
    win.blit(SMALL_FONT.render("Mô phỏng tìm đường bằng A*, BFS, Dijkstra", True, CYAN), (PANEL_X + 20, 66))

    desc_lines = [
        "Nhiệm vụ: robot tìm đường ngắn nhất",
        "đến vị trí đơn hàng và tránh các kệ hàng.",
        "Có thể đổi map, đổi đơn hàng, đổi robot."
    ]
    for i, line in enumerate(desc_lines):
        win.blit(SMALL_FONT.render(line, True, MUTED), (PANEL_X + 20, 96 + i * 20))

    for b in get_buttons():
        draw_button(win, b, algorithm_name)

    y = 400
    win.blit(MID_FONT.render("Chú thích", True, YELLOW), (PANEL_X + 18, y))
    draw_legend_item(win, y + 32, "Robot / điểm xuất phát", ROBOT)
    draw_legend_item(win, y + 57, "Đơn hàng / điểm giao", ORDER)
    draw_legend_item(win, y + 82, "Kệ hàng / vật cản", SHELF)
    draw_legend_item(win, y + 107, "Ô đang xét", OPEN)
    draw_legend_item(win, y + 132, "Ô đã duyệt", CLOSED)
    draw_legend_item(win, y + 157, "Đường đi tối ưu", PATH)

    y = 592
    win.blit(MID_FONT.render("Trạng thái", True, YELLOW), (PANEL_X + 18, y))
    for i, line in enumerate(wrap_text(message, 42)[:2]):
        win.blit(TINY_FONT.render(line, True, CYAN), (PANEL_X + 18, y + 28 + i * 17))

    y = 648
    win.blit(MID_FONT.render("Thống kê", True, YELLOW), (PANEL_X + 18, y))
    for i, line in enumerate(wrap_text(stats_text, 46)[:2]):
        win.blit(TINY_FONT.render(line, True, WHITE), (PANEL_X + 18, y + 25 + i * 17))

def draw_top_labels(win):
    title = MID_FONT.render("KHO HÀNG 2D: Robot → Đơn hàng | Kệ hàng là vật cản", True, WHITE)
    win.blit(title, (GRID_OFFSET_X, 0))


def wrap_text(text, max_chars):
    words = text.split()
    lines, current = [], ""
    for w in words:
        if len(current) + len(w) + 1 <= max_chars:
            current = (current + " " + w).strip()
        else:
            if current:
                lines.append(current)
            current = w
    if current:
        lines.append(current)
    return lines or [""]


def draw(win, grid, rows, grid_size, message, algorithm_name, stats_text, compare_text=""):
    win.fill(BG)
    # grid backing card
    pygame.draw.rect(win, color("#1E293B"), (GRID_OFFSET_X - 5, GRID_OFFSET_Y - 5, grid_size + 10, grid_size + 10), border_radius=10)
    for row in grid:
        for spot in row:
            spot.draw(win)
    draw_grid_lines(win, rows, grid_size)
    draw_panel(win, message, algorithm_name, stats_text, compare_text)
    pygame.display.update()


def get_clicked_pos(pos, rows, grid_size):
    x, y = pos
    if not (GRID_OFFSET_X <= x < GRID_OFFSET_X + grid_size and GRID_OFFSET_Y <= y < GRID_OFFSET_Y + grid_size):
        return None
    row = (y - GRID_OFFSET_Y) // CELL_SIZE
    col = (x - GRID_OFFSET_X) // CELL_SIZE
    return row, col


def save_screenshot(win):
    folder = "screenshots"
    os.makedirs(folder, exist_ok=True)
    filename = datetime.now().strftime("warehouse_demo_%Y%m%d_%H%M%S.png")
    path = os.path.join(folder, filename)
    pygame.image.save(win, path)
    return path


def reconstruct_path(came_from, current, draw_function, visualize=True):
    path_length = 0
    while current in came_from:
        current = came_from[current]
        path_length += 1
        if current in came_from:
            current.make_path()
        if visualize:
            draw_function()
            pygame.time.delay(3)
    return path_length


def algorithm_astar(draw_function, grid, start, end, visualize=True):
    count = 0
    open_set = PriorityQueue()
    open_set.put((0, count, start))
    came_from = {}
    g_score = {spot: float("inf") for row in grid for spot in row}
    f_score = {spot: float("inf") for row in grid for spot in row}
    g_score[start] = 0
    f_score[start] = heuristic(start.get_pos(), end.get_pos())
    closed_set = set()
    visited_nodes = 0
    start_time = time.perf_counter()
    while not open_set.empty():
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
        current = open_set.get()[2]
        if current in closed_set:
            continue
        closed_set.add(current)
        visited_nodes += 1
        if current == end:
            path_length = reconstruct_path(came_from, end, draw_function, visualize)
            start.make_start(); end.make_end()
            return True, path_length, visited_nodes, time.perf_counter() - start_time
        for neighbor in current.neighbors:
            temp_g = g_score[current] + 1
            if temp_g < g_score[neighbor]:
                came_from[neighbor] = current
                g_score[neighbor] = temp_g
                f_score[neighbor] = temp_g + heuristic(neighbor.get_pos(), end.get_pos())
                if neighbor not in closed_set:
                    count += 1
                    open_set.put((f_score[neighbor], count, neighbor))
                    if neighbor != end:
                        neighbor.make_open()
        if visualize:
            draw_function()
            time.sleep(ANIMATION_DELAY)
        if current != start:
            current.make_closed()
    return False, 0, visited_nodes, time.perf_counter() - start_time


def algorithm_bfs(draw_function, grid, start, end, visualize=True):
    queue = deque([start])
    visited = {start}
    came_from = {}
    visited_nodes = 0
    start_time = time.perf_counter()
    while queue:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
        current = queue.popleft()
        visited_nodes += 1
        if current == end:
            path_length = reconstruct_path(came_from, end, draw_function, visualize)
            start.make_start(); end.make_end()
            return True, path_length, visited_nodes, time.perf_counter() - start_time
        for neighbor in current.neighbors:
            if neighbor not in visited:
                visited.add(neighbor)
                came_from[neighbor] = current
                queue.append(neighbor)
                if neighbor != end:
                    neighbor.make_open()
        if visualize:
            draw_function()
            time.sleep(ANIMATION_DELAY)
        if current != start:
            current.make_closed()
    return False, 0, visited_nodes, time.perf_counter() - start_time


def algorithm_dijkstra(draw_function, grid, start, end, visualize=True):
    count = 0
    open_set = PriorityQueue()
    open_set.put((0, count, start))
    came_from = {}
    distance = {spot: float("inf") for row in grid for spot in row}
    distance[start] = 0
    visited = set()
    visited_nodes = 0
    start_time = time.perf_counter()
    while not open_set.empty():
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
        current_distance, _, current = open_set.get()
        if current in visited:
            continue
        visited.add(current)
        visited_nodes += 1
        if current == end:
            path_length = reconstruct_path(came_from, end, draw_function, visualize)
            start.make_start(); end.make_end()
            return True, path_length, visited_nodes, time.perf_counter() - start_time
        for neighbor in current.neighbors:
            temp = current_distance + 1
            if temp < distance[neighbor]:
                distance[neighbor] = temp
                came_from[neighbor] = current
                count += 1
                open_set.put((temp, count, neighbor))
                if neighbor != end:
                    neighbor.make_open()
        if visualize:
            draw_function()
            time.sleep(ANIMATION_DELAY)
        if current != start:
            current.make_closed()
    return False, 0, visited_nodes, time.perf_counter() - start_time


def run_selected_algorithm(algorithm_name, draw_function, grid, start, end, visualize=True):
    if algorithm_name == "A*":
        return algorithm_astar(draw_function, grid, start, end, visualize)
    if algorithm_name == "BFS":
        return algorithm_bfs(draw_function, grid, start, end, visualize)
    if algorithm_name == "Dijkstra":
        return algorithm_dijkstra(draw_function, grid, start, end, visualize)
    return False, 0, 0, 0


def clone_kinds(grid):
    return [[spot.kind for spot in row] for row in grid]


def restore_kinds(grid, kinds, start, end):
    for r in range(ROWS):
        for c in range(ROWS):
            grid[r][c].kind = kinds[r][c]
    if start:
        start.make_start()
    if end:
        end.make_end()


def main(win, grid_size):
    grid = make_grid(ROWS, grid_size)
    start = grid[26][2]
    end = grid[4][27]
    apply_warehouse_layout(grid)
    start = grid[26][2]
    end = grid[4][27]
    start.make_start(); end.make_end()

    algorithm_name = "A*"
    message = "Sàn demo: Robot ở khu nhận hàng, đơn hàng ở cuối kho. Bấm CHẠY để xem AI tìm đường."
    stats_text = "Chưa chạy. 1 ô = 1m, tốc độ robot = 1.2m/s."
    compare_text = ""

    def draw_current():
        draw(win, grid, ROWS, grid_size, message, algorithm_name, stats_text, compare_text)

    def run_search():
        nonlocal message, stats_text, compare_text
        if start is None or end is None:
            message = "Cần đặt Robot và Đơn hàng trước khi chạy."
            return
        clear_search_visuals(grid, start, end)
        update_all_neighbors(grid)
        message = f"Đang chạy {algorithm_name} để robot tìm đường tới đơn hàng..."
        result = run_selected_algorithm(algorithm_name, draw_current, grid, start, end, True)
        found, path_length, visited_nodes, elapsed_time = result
        if found:
            distance_m = path_length * METERS_PER_CELL
            delivery_time = distance_m / ROBOT_SPEED_MPS
            message = f"{algorithm_name}: Tìm thấy lộ trình giao hàng tối ưu."
            stats_text = f"Đường đi={path_length} ô ({distance_m}m) | Đã duyệt={visited_nodes} ô | CPU={elapsed_time:.5f}s | Ước tính giao={delivery_time:.1f}s"
        else:
            message = f"{algorithm_name}: Không có đường đi, kho bị chặn."
            stats_text = f"Không có đường | Đã duyệt={visited_nodes} ô | CPU={elapsed_time:.5f}s"

    def compare_algorithms():
        nonlocal message, stats_text, compare_text
        if start is None or end is None:
            message = "Cần đặt Robot và Đơn hàng trước khi so sánh."
            return
        base = clone_kinds(grid)
        results = []
        for name in ["A*", "BFS", "Dijkstra"]:
            restore_kinds(grid, base, start, end)
            clear_search_visuals(grid, start, end)
            update_all_neighbors(grid)
            found, length, visited, elapsed = run_selected_algorithm(name, draw_current, grid, start, end, False)
            results.append((name, found, length, visited, elapsed))
        restore_kinds(grid, base, start, end)
        best = min([r for r in results if r[1]], key=lambda x: (x[2], x[3], x[4]), default=None)
        if best:
            stats_text = " | ".join([f"{n}: {l}ô, {v} duyệt, {t:.5f}s" if ok else f"{n}: lỗi" for n, ok, l, v, t in results])
            message = f"So sánh xong. Tốt nhất theo đường đi/số ô duyệt: {best[0]}."
        else:
            stats_text = "Tất cả thuật toán đều không tìm thấy đường."
            message = "Kho hàng hiện tại đang bị chặn đường."

    def handle_action(action):
        nonlocal grid, start, end, algorithm_name, message, stats_text, compare_text
        if action == "ASTAR":
            algorithm_name = "A*"; message = "Đã chọn A*. Phù hợp nhất khi có heuristic Manhattan."
        elif action == "BFS":
            algorithm_name = "BFS"; message = "Đã chọn BFS. Đảm bảo đường ngắn trên grid không trọng số nhưng duyệt nhiều ô."
        elif action == "DIJKSTRA":
            algorithm_name = "Dijkstra"; message = "Đã chọn Dijkstra. Phù hợp khi mở rộng sang chi phí đường đi khác nhau."
        elif action == "RUN":
            run_search()
        elif action == "COMPARE":
            compare_algorithms()
        elif action == "WAREHOUSE":
            apply_warehouse_layout(grid)
            start = grid[26][2]; end = grid[4][27]
            start.make_start(); end.make_end()
            stats_text = "Đã tạo lại layout kho hàng."
            message = "Layout kho hàng mới: kệ hàng, lối đi, pallet chặn ngẫu nhiên."
        elif action == "RANDOM_ORDER":
            clear_search_visuals(grid, start, end)
            if end:
                end.reset()
            end = random_free_spot(grid)
            if end:
                end.make_end()
            stats_text = "Đã đổi vị trí đơn hàng ngẫu nhiên."
            message = "Đơn hàng mới đã được đặt ở một vị trí khác trong kho."
        elif action == "RANDOM_ROBOT":
            clear_search_visuals(grid, start, end)
            if start:
                start.reset()
            start = random_free_spot(grid)
            if start:
                start.make_start()
            stats_text = "Đã đổi vị trí robot ngẫu nhiên."
            message = "Robot đã chuyển sang vị trí xuất phát mới."
        elif action == "CLEAR":
            clear_search_visuals(grid, start, end)
            stats_text = "Đã xóa màu tìm kiếm, giữ lại robot/đơn hàng/kệ hàng."
            message = "Sẵn sàng chạy lại thuật toán."
        elif action == "RESET":
            grid = make_grid(ROWS, grid_size)
            start = None; end = None
            stats_text = "Đã reset."
            message = "Click trái: đặt Robot → đặt Đơn hàng → vẽ kệ hàng. Hoặc bấm ĐỔI MAP."
        elif action == "SAVE":
            path = save_screenshot(win)
            message = f"Đã lưu ảnh demo: {path}"

    run = True
    while run:
        draw_current()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False
            if event.type == pygame.MOUSEBUTTONDOWN:
                pos = pygame.mouse.get_pos()
                action = get_button_action(pos)
                if action:
                    handle_action(action); continue
                clicked = get_clicked_pos(pos, ROWS, grid_size)
                if clicked:
                    r, c = clicked
                    spot = grid[r][c]
                    if event.button == 1:
                        if start is None and spot != end:
                            start = spot; start.make_start(); message = "Đã đặt Robot. Tiếp theo đặt Đơn hàng."
                        elif end is None and spot != start:
                            end = spot; end.make_end(); message = "Đã đặt Đơn hàng. Có thể vẽ kệ hàng hoặc bấm CHẠY."
                        elif spot != start and spot != end:
                            spot.make_barrier(); message = "Đã thêm kệ hàng/vật cản."
                    elif event.button == 3:
                        if spot == start:
                            start = None; spot.reset(); message = "Đã xóa Robot."
                        elif spot == end:
                            end = None; spot.reset(); message = "Đã xóa Đơn hàng."
                        else:
                            spot.reset(); message = "Đã xóa ô đang chọn."
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_1, pygame.K_KP1): handle_action("ASTAR")
                elif event.key in (pygame.K_2, pygame.K_KP2): handle_action("BFS")
                elif event.key in (pygame.K_3, pygame.K_KP3): handle_action("DIJKSTRA")
                elif event.key == pygame.K_SPACE: handle_action("RUN")
                elif event.key == pygame.K_w: handle_action("WAREHOUSE")
                elif event.key == pygame.K_o: handle_action("RANDOM_ORDER")
                elif event.key == pygame.K_r: handle_action("RANDOM_ROBOT")
                elif event.key == pygame.K_v: handle_action("COMPARE")
                elif event.key == pygame.K_x: handle_action("CLEAR")
                elif event.key == pygame.K_c: handle_action("RESET")
                elif event.key == pygame.K_s: handle_action("SAVE")
    pygame.quit()


if __name__ == "__main__":
    main(WIN, GRID_SIZE)
