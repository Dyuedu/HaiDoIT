# Research: Bronze giữ được file raw bị ghi lại

Ngày 2026-12-08.

- https://github.com/dlt-hub/dlt/tree/02cc4d65ca10aad099b438ab518b2b994fc7c0b9 : dlt nhận diện bản ghi bằng hash nội dung của dòng (row hash) khi nguồn không có khóa ổn định, thay vì vị trí hay số đếm. Lấy ý tưởng: hash nội dung làm khóa chống trùng khi nạp tăng dần. Không lấy thư viện: thêm dependency và state riêng cho một việc vài dòng code; lake vẫn là nơi giữ trạng thái duy nhất như #363.

Phương án đã loại:

- Ghi cả file mỗi đêm không so trùng: đơn giản nhất nhưng TopCV có 21 MB/ngày và đang tăng, đĩa VPS còn khoảng 9 GB.
- Watermark theo `job_url`: bỏ mất các phiên bản nội dung mới của cùng một tin (JD sửa lương, sửa mô tả).
- Sửa crawler cho cùng ghi nối thêm: phải đụng 8 crawler và vẫn không giải quyết TopCV dựng lại từ SQLite.
