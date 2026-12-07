# Tasks: Ngoại ngữ theo vai trò (#115)

Task test đứng trước task code.

## #176 Ghi ngôn ngữ bắt buộc hay điểm cộng

- [x] T001 Test: bộ câu có nhãn (38 ca) và các ca phụ ở `tests/domain/test_gh115_languages.py`
- [x] T002 Test: `ingest` lưu `languages`, kho không chứa JD (`tests/steps/test_gh115_language_steps.py`, `tests/db/test_gh115_language_columns.py`)
- [x] T003 Code: `haido_core/domain/languages.py`, mục `[languages]` trong `config/classify.toml`, `haido_core/config.py`, `classify.py`
- [x] T004 Code: migration 0012 (cột `languages`), `tables.py`, `snapshot_store.py`, `steps/ingest.py`

## #177 Tổng hợp tỷ trọng

- [x] T005 Test: `tests/domain/test_gh115_language_aggregate.py`
- [x] T006 Code: `haido_core/domain/language_shares.py`, `steps/aggregate.py`, bảng `stat_language_shares`, `replace_stats`

## #175 Hình dạng response và dữ liệu giả

- [x] T007 Test: `tests/api/test_gh115_language_shares.py`, `test_gh115_language_shares_stat.py`, các test AD-17 liệt kê route
- [x] T008 Code: `haido_api/schemas/market.py`, `language_shares.py`, `fake_market.py`, `stat_market.py`, `routes/market.py`, fixture giả, `docs/api`

## #178 Màn hình

- [x] T009 Test: `web/tests/gh178-*`
- [x] T010 Code: `web/lib/language-shares*.ts`, `language-shares-section.tsx`, `skill-profile-screen.tsx`

## #179 Kiểm thử và cổng

- [x] T011 Mỗi AC của #115 có một test mang mã FR/AD; `tests/tools/test_gh115_ad7_ad11.py`
- [x] T012 Đo độ chính xác trên mẫu 50 tin thật (ghi ở `tdd.md`)
- [x] T013 Chạy bộ test có Postgres (đợt review 2026-12-07, container `haido-local-postgres-1`)

## Đợt review 2026-12-07

- [x] T014 Test trước, rồi code: luật đọc ngoại ngữ (ca 1 đến 7 của review), `tests/domain/test_gh115_languages.py`
- [x] T015 Test trước, rồi code: `n_entry` ở API và dòng "Đọc được X/Y tin entry" ở màn
- [x] T016 Test trước, rồi code: tiêu điểm của "Thử lại" ở mục Ngoại ngữ; test ngày snapshot của mục
- [x] T017 Đổi tên test `fr19` sang mã AD và số issue; sửa `spec.md`
- [x] T018 Kiểm thử đột biến (xóa một nhánh luật rồi chạy test) và ghi lệnh, số đỏ
- [x] T019 Viết lại vòng ghi của 42 spec cũ cho đúng từng issue
- [x] T020 Mẫu 24 tin có chữ điểm cộng gần chữ ngoại ngữ: độ chính xác và độ phủ mức điểm cộng
