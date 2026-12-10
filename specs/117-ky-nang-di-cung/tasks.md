# Tasks: Kỹ năng hay đi cùng nhau (#117)

Task test đứng trước task code.

## #184 Hình dạng response và dữ liệu giả

- [x] T001 Test: `tests/api/test_gh117_skill_pairs.py` (thứ tự, giới hạn 10, bộ lọc đặt kỹ năng đứng đầu, `unknown_skill`, `not_enough_data`, ok rỗng), các test AD-17 liệt kê route
- [x] T002 Code: `haido_api/schemas/market.py`, `haido_api/skill_pairs.py`, `fake_market.py`, `market_source.py`, `routes/market.py`, fixture `skill_pairs`, `display_policy.py`, `envelope.py`, `docs/api`

## #185 Đếm

- [x] T003 Test: `tests/domain/test_gh117_skill_pairs_domain.py` (quy tắc hợp, mẫu số đã quét, a < b, thưa, dưới `min_sample`, vai trò `all`, `n` lệch)
- [x] T004 Test: `tests/db/test_gh117_skill_pairs_table.py`, `tests/steps/test_gh117_skill_pairs_steps.py`, `tests/api/test_gh117_skill_pairs_stat.py`, `tests/tools/test_gh117_ad7.py`
- [x] T005 Code: `haido_core/domain/skill_pairs.py`, migration 0017, `tables.py`, `snapshot_store.py`, `steps/aggregate.py`, `stat_market.py`

## #186 Màn hình (tác nhân web)

- [x] T006 Test: `web/tests/gh117-skill-pairs-view.test.ts`, `web/tests/gh117-skill-pairs-screen.test.tsx`, fixture sinh từ API giả
- [x] T007 Code: `web/lib/skill-pairs*.ts`, `web/app/ky-nang-di-cung/page.tsx`, `web/app/components/skill-pairs/*`, `skill-list.tsx`, `skill-profile-screen.tsx`

## #187 Kiểm thử và cổng

- [x] T008 Mỗi AC của #117 có một test mang mã AD; `tests/tools/test_gh117_ad7.py`
- [x] T009 Chạy bộ test có Postgres, `ruff`, `tools/gates/check_gates.py`, alembic một head
- [x] T010 Ghi vòng sửa cho các issue cũ đã đụng các file chung (plan, spec, tdd)

## Đợt 2026-12-08 sửa review

- [x] T011 Test: `tests/api/test_gh117_skill_pairs_stat.py` (cùng snapshot với `skill-rates`, 404 trước 0017, `n_scanned` lệch, mã ngoài từ vựng), `tests/tools/test_gh117_ad7.py` (không hàm gộp), `tests/api/test_ad17_web_fixtures.py` (fixture), `web/tests/gh117-*` (kỹ năng khác kỹ năng lọc, tên truy cập)
- [x] T012 Code: `haido_api/stat_market.py`, `haido_api/skill_pairs.py`, `web/lib/skill-pairs-view.ts`, `web/app/components/skill-profile/skill-list.tsx`
- [x] T013 Sửa test cũ `fr22-mo-lo-trinh-tu-ky-nang` (#153) và `fr18-fr19-us-a2-ac` (#154) cho liên kết lộ trình; ghi vào spec các issue đã đụng
- [x] T014 Đổi tên test mang mã AD; chạy lại bản test cũ của head Alembic trên cây mới (RED thật, ghi ở `tdd.md`)

- [x] T-DEC6 Test: câu trên màn không có chữ số ngoài ô số (#132), chạy RED thật
- [x] T-DEC6 Code: câu dẫn bỏ số, thêm `nText` "Tính trên <n> tin"
