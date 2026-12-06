# Tasks: Thứ tự lộ trình qua phép 8

- [x] T001 Viết `tests/api/test_gh213_order_path.py` (AC1: bằng `order_path`, đổi nhóm, cạnh thắng, ánh xạ nhóm, không còn `order_key`, lỗi phép 8, API theo hai θ; AC2: xáo đầu vào, hai `PYTHONHASHSEED`).
- [x] T002 Chạy test, ghi RED vào `tdd.md`.
- [x] T003 `haido_api/schemas/learning_path.py`: `band_of`, `path_skill_input`, `ordered_codes`; bỏ `order_key`.
- [x] T004 `haido_api/learning_path.py`: `order_topics`, `build_stages` dùng phép 8.
- [x] T005 `haido_api/advisor_service.py`: dùng `ordered_codes`.
- [x] T006 Ghi GREEN, chạy mutant, chạy toàn bộ test, ruff, cổng.
- [x] T007 Thêm một dòng đợt sửa vào `tdd.md` của các spec cũ cùng file.

- [x] T-371 Đợt #371 (2026-12-05): `test_gh213_order_path.py` bỏ `REVIEWED`
