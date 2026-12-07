# Tasks: Bỏ bước giảng viên rà soát nội dung lộ trình

- [x] T001 Test `tests/api/test_gh371_noi_dung_lo_trinh.py` và sửa các test fr22, gh213 (RED)
- [x] T002 `stat_path.py`, `stat_market.py`, xóa `draft_path.py`, `demo.py`, `learning_path.json`, `check_gates.py`
- [x] T003 Docs: `envelope-meta.md`, `vocabulary.md`, `openapi.json`, chú thích compose
- [x] T004 Cập nhật spec #212, #213, #216, #217 và các issue chung file
- [x] T005 `uv run pytest -q`, `ruff check .`, cổng (GREEN)
- [x] T006 Đợt review 2026-12-05: test trước (RED), rồi `stat_path.py` kiểm hình dạng toàn phần, từ vựng thật, URL; đổi tên `test_fr22_learning_path_draft.py` thành `test_gh371_lo_trinh_demo.py`; test không ghim danh sách vai trò; test `ready` nhiều cấp; ghi giới hạn đã biết vào spec #216 và #371

## Đợt 2026-12-07 (#121, DEC-14 sửa)

- [x] Test trước: `tests/api/test_gh121_tai_lieu_lo_trinh.py`, sửa các test cũ sang `resources`, `web/tests/gh121-tai-lieu-lo-trinh.test.tsx`; chạy, ghi RED ở `tdd.md`.
- [x] Code: kiểm lúc nạp (`stat_path.py`), schema, `missing_codes`, bản giả, lộ trình từ CV, cổng FR-24, fixture web (sinh lại từ API giả), validator và view web, ngăn kỹ năng, câu `not_on_path`, tài liệu API.
- [x] Ghi GREEN ở `tdd.md`.
- [ ] Viết lại `haido_api/content/learning_path.json` theo hình mới (agent nội dung, ngoài phạm vi đợt này); sau đó chạy lại các test đọc file thật.

## Đợt 2026-12-07 (sửa theo review của #121)

- [x] Test trước: luật URL (loader, schema, luồng CV, web), `resource_domains` rộng, luồng CV (nội dung hợp lệ, sai thì dự phòng, nút vai trò thắng, URL mô hình, trùng, tiêu đề), `not_on_path` ở hai luồng, bản giả thiếu nút, chủ đề ORM, web (URL, thứ tự, `not_ready`, liên kết dài, khóa React, fixture); chạy, ghi RED ở `tdd.md`.
- [x] Code theo `plan.md`, sinh lại fixture web và `openapi.json`; ghi GREEN ở `tdd.md`.
- [x] Viết lại `haido_api/content/learning_path.json` theo hình mới (đã làm trong thay đổi này; dòng "agent nội dung, ngoài phạm vi" ở đợt trước không còn đúng).
