# Kế hoạch

Bổ sung nội dung kỹ năng vào `haido_api/content/learning_path.json`. Kế hoạch thực hành biên soạn lưu ở `web/lib/study-guides.json` và hiển thị trong Cố Vấn độc lập với trạng thái số liệu. Giữ nguồn tỷ lệ, đồ thị tiên quyết và hợp đồng API hiện hành. Test ở `tests/api/test_advisor_learning_path_coverage.py` và `web/tests/advisor-study-guide.test.tsx`.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả). Danh sách file và task của kế hoạch này không đổi.
