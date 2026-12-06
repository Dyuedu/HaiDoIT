# Red–Green

## RED 2026-12-06

pytest tests/api/test_fr41_evaluation.py: lỗi thu thập vì chưa có tầng lưu và xuất phiên.

## GREEN cục bộ 2026-12-07

Test PostgreSQL xác nhận hoàn tất lặp bị từ chối. Cần xác nhận đủ ba nút trong buổi thử nghiệm.

## RED proxy Next.js 2026-12-07

Chrome và Vitest phát hiện upstream 204 bị đổi thành 502 vì proxy tạo body cho response không có nội dung.

## GREEN proxy Next.js 2026-12-07

Hai suite tập trung qua 7 ca. Chrome 360×640 đi từ khảo sát đầu, mở khảo sát cuối bằng nút sao chép link và nhận xác nhận, qua API và PostgreSQL cục bộ.
