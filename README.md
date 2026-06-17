# Warehouse Delivery Robot AI

Đề tài: **Mô phỏng robot giao hàng trong kho sử dụng thuật toán tìm đường A\*, BFS và Dijkstra**.

## Ý tưởng

Chương trình mô phỏng một robot trong kho hàng 2D. Robot cần tìm đường ngắn nhất từ khu vực xuất phát tới vị trí đơn hàng, đồng thời tránh các kệ hàng và vật cản trong kho.

## Chức năng chính

- Đặt vị trí Robot.
- Đặt vị trí Đơn hàng.
- Vẽ kệ hàng/vật cản.
- Tạo layout kho hàng tự động.
- Chạy thuật toán A\*, BFS hoặc Dijkstra.
- Hiển thị quá trình duyệt ô và đường đi tối ưu.
- So sánh 3 thuật toán bằng nút `COMPARE`.
- Tính thống kê:
  - độ dài đường đi,
  - số ô đã duyệt,
  - thời gian CPU,
  - thời gian giao hàng ước tính.
- Lưu ảnh demo bằng nút `SAVE`.

## Cách chạy

Cài thư viện:

```bash
pip install -r requirements.txt
```

Chạy chương trình:

```bash
python main.py
```

Hoặc chạy file:

```bash
run.bat
```

## Phím tắt

| Phím | Chức năng |
|---|---|
| 1 | Chọn A\* |
| 2 | Chọn BFS |
| 3 | Chọn Dijkstra |
| Space | Chạy thuật toán |
| V | So sánh 3 thuật toán |
| W | Tạo layout kho hàng |
| X | Xóa kết quả tìm kiếm |
| C | Reset toàn bộ |
| S | Lưu ảnh demo |

## Ý nghĩa màu sắc

| Màu | Ý nghĩa |
|---|---|
| Xanh lá | Robot |
| Đỏ | Đơn hàng |
| Xám đậm | Kệ hàng / vật cản |
| Cam | Ô đang xét |
| Xanh dương | Ô đã duyệt |
| Tím | Đường đi tối ưu |

## Kịch bản demo

1. Mở chương trình.
2. Bấm `WAREHOUSE` để tạo kho hàng.
3. Bấm `RUN` để robot tìm đường bằng thuật toán đang chọn.
4. Đổi thuật toán bằng `A*`, `BFS`, `DIJKSTRA`.
5. Bấm `COMPARE` để so sánh hiệu quả.
6. Ghi nhận kết quả thống kê để đưa vào báo cáo.

## Hướng phát triển

- Nhiều robot cùng lúc.
- Nhiều đơn hàng cần giao theo thứ tự tối ưu.
- Vật cản động như xe nâng, pallet di chuyển.
- Thêm trọng số cho từng loại đường: đường chính nhanh hơn, khu vực đông xe chậm hơn.
