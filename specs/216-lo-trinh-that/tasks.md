# Tasks: API trả lộ trình đã xếp kèm tỷ lệ của từng kỹ năng

- [x] T001 Test `not_ready`, `ready`, dấu rà soát, AD-7, cổng FR-24
- [x] T002 `stat_path.py`, `StatMarket.learning_path`, chuyển nội dung, `draft_path.py`
- [x] T003 Cổng FR-24, tài liệu API, chú thích compose.prod
- [x] T004 Chạy `main:app` và app demo trên snapshot thật
- [x] T005 Cập nhật specs #138, #212, #217, #309 và các issue chung file
- [ ] T006 Nối thứ tự của #213
- [ ] T007 Đánh dấu rà soát khi có biên bản (#96, #214, #215)

- [x] T-230 Cập nhật 2026-11-27 theo #230: thêm nguồn `posting_check` (và các mục cộng thêm) vào các file của issue này; kiểm bằng `tdd.md` mục "Đợt sửa 2026-11-27"

- [x] T-371 Đợt #371 (2026-12-05): bỏ cổng rà soát theo DEC-14; T007 (đánh dấu rà soát khi có biên bản) không còn cần

## Đợt 2026-12-07 (#121, DEC-14 sửa)

- [x] Test trước: `tests/api/test_gh121_tai_lieu_lo_trinh.py`, sửa các test cũ sang `resources`, `web/tests/gh121-tai-lieu-lo-trinh.test.tsx`; chạy, ghi RED ở `tdd.md`.
- [x] Code: kiểm lúc nạp (`stat_path.py`), schema, `missing_codes`, bản giả, lộ trình từ CV, cổng FR-24, fixture web (sinh lại từ API giả), validator và view web, ngăn kỹ năng, câu `not_on_path`, tài liệu API.
- [x] Ghi GREEN ở `tdd.md`.
- [ ] Viết lại `haido_api/content/learning_path.json` theo hình mới (agent nội dung, ngoài phạm vi đợt này); sau đó chạy lại các test đọc file thật.
