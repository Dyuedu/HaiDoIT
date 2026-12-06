# Tasks: Đọc tin dán bằng model

- [x] T001 Test `tests/api/test_gh231_posting_rate_limit.py` (mặc định 10, 429, bộ đếm riêng, 0 tắt, XFF, thứ tự với 413)
- [x] T002 Test `tests/api/test_gh232_model_reader.py` và `tests/fixtures/posting_injection.json` (schema, payload cổng, lỗi, prompt, chống bịa, AD-11, 21 ca injection, #238)
- [x] T003 Test `tests/api/test_gh239_soi_tin_ac.py` (bảng AC của #124) và `tests/deploy/test_gh232_prod_khoa_claude.py`
- [x] T004 Chạy RED thật, ghi `tdd.md`
- [x] T005 Cổng: `output_schema`, `load_gate_config(section=)`, `config/extract.toml`
- [x] T006 `haido_api/rate_limit.py` và dependency của route
- [x] T007 `ModelPostingReader`
- [x] T008 `deploy/compose.prod.yml`, `.env.example`, `tests/conftest.py`
- [x] T009 Cập nhật specs #230, #350, #309, #234 (đợt #232)
- [x] T010 GREEN: `tests/api`, phần còn lại, ruff, cổng
- [x] T012 (2026-12-06, review fixes) Test trước: kênh liên hệ, hạn tổng, kết nối 3 giây chỉ của posting_read, lương vô hiệu hóa, truy số, mã kỹ năng ngắn, trích dẫn (Cf, nháy, 4 ký tự, ranh giới, phủ định), kỹ năng trùng và `mentions`, khóa rỗng, cảnh báo deploy, bảng #239 khớp đúng tiêu đề; 12 ca injection mới
- [x] T013 (2026-12-06) Mã: `gate.py`, `config/extract.toml`, `posting_read.py`, `vps-deploy.sh`; sửa chú thích còn nói "chưa cài đặt"; cập nhật spec, plan, tdd
- [ ] T011 (sau deploy) đo trên prod 10 tin, mỗi tin ≤ 15 giây (#238) và chạy bộ injection với model thật (#108); ghi vào `tdd.md`
