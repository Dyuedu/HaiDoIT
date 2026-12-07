# RED và GREEN

## RED

- `pytest tests/api/test_advisor_learning_path_coverage.py`: một ca đỏ vì nội dung chỉ có Backend và Data Engineer.
- `npm test -- tests/advisor-study-guide.test.tsx`: một suite đỏ vì chưa có thành phần kế hoạch thực hành.

## GREEN

- Chạy các bộ test `test_fr22_learning_path*`, `test_advisor_learning_path_coverage.py` và `test_advisor_roadmap.py` trên PostgreSQL thử nghiệm: 177 test qua.
- Chạy Vitest cho kế hoạch thực hành, sơ đồ lộ trình, luồng đọc CV và chia sẻ: 80 test qua. ESLint cho các file web đã sửa, TypeScript và build Next.js đều qua.
- Cổng kiến trúc của CI: 10 cổng qua.
- Mở 70 URL khác nhau của tài liệu theo chặng và tài liệu kỹ năng dùng cho vai trò mới: tất cả trả HTTP 200. Tỷ lệ kỹ năng entry trên API công khai có giao với danh mục biên soạn ở cả 16 vai trò cụ thể.
- Chờ nhóm rà soát nội dung trong PR và xác nhận endpoint trên production sau khi phát hành.

## Hồi quy khi mở rộng độ phủ

- RED: CI Python ở a780c75 báo 18 ca đỏ. Fixture tạo trùng ô AI/ML và Frontend, dùng Frontend làm ví dụ thiếu lộ trình, hoặc đòi mọi vai trò có chặng chọn một.
- GREEN: 82 test qua trên PostgreSQL, gồm ba suite bị ảnh hưởng và kiểm tra độ phủ. Dùng Vai trò khác để kiểm tra trạng thái thiếu lộ trình. Chặng chọn một vẫn phải có ít nhất hai lựa chọn và hành vi chọn một của Backend vẫn được kiểm.
