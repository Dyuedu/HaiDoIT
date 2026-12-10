# Tasks: Bậc thang cấp bậc (#118)

Task test đứng trước task code.

## #188 Hình dạng response và dữ liệu giả

- [x] T001 Test: `tests/api/test_gh118_level_ladder.py` (sáu cấp, đếm từ `seniority_mix`, bước `ok` và `not_enough_data`, giới hạn 5, 422/404), `test_gh118_level_ladder_builder.py`, các test AD-17 liệt kê route và fixture web
- [x] T002 Code: `haido_api/schemas/market.py`, `haido_api/level_ladder.py`, `fake_market.py`, `market_source.py`, `routes/market.py`, khóa `level_ladder` của `fake_market.json`, `docs/api`

## #189 Đếm tin mỗi cấp

- [x] T003 Test: `test_gh118_level_ladder_stat.py` (số đếm từ `seniority_mix`, thiếu khóa là 0, `n_total`, một snapshot), `tests/tools/test_gh118_ad7.py`
- [x] T004 Code: `haido_api/stat_market.py` (`level_ladder`, `_ladder_cell`)

## #190 Kỹ năng tăng tỷ lệ giữa hai cấp

- [x] T005 Test: `test_gh118_level_ladder_builder.py` (29/30, chỉ kỹ năng tăng, thứ tự, hòa, giới hạn, ok rỗng, mã ngoài từ vựng), `test_gh118_level_ladder_stat.py`
- [x] T006 Code: `haido_api/level_ladder.py`, `haido_api/stat_market.py` (`_ladder_rates`, `_ladder_scanned`)

## #191 Lương theo cấp

- [x] T007 (2026-12-09, #191) Backend của AC4 theo DEC-10 #136: `levels[].pay`, bản giả, fixture. Phần web (cột lương và ghi chú) xong cùng ngày. Xem `specs/191-luong-theo-cap/tasks.md`.

## #192 Màn hình (tác nhân web)

- [x] T008 Test: `web/tests/gh118-*` với fixture `level-ladder-*.json`
- [x] T009 Code: `web/lib/level-ladder*.ts`, `web/app/bac-thang-cap-bac/page.tsx`, `web/app/components/level-ladder/*`, `skill-profile-screen.tsx`

## #193 Kiểm thử và cổng

- [x] T014 (sau review 2026-12-08) Test trước, rồi code: AC5 trừ tên kỹ năng (web và API), khóa đúng của response, `LADDER_LEVELS` bằng config, cấp lạ bị bỏ, thật = giả; xem "Đợt 2026-12-08 sửa review" ở `tdd.md`.

- [x] T010 Mỗi AC của #118 (trừ AC4) có một test mang mã AD; `tests/tools/test_gh118_ad7.py`
- [x] T011 Fixture web sinh từ API giả và so trong `tests/api/test_ad17_web_fixtures.py`
- [x] T012 Chạy bộ test có Postgres, `ruff`, `tools/gates/check_gates.py`
- [x] T013 Ghi đợt "2026-12-08 (#118)" cho các issue cũ đã đụng các file chung (plan, spec, tdd)

- [x] T-DEC6 Test: câu trên màn không có chữ số ngoài ô số (#132), chạy RED thật
- [x] T-DEC6 Code: câu dẫn bỏ số, thêm `nText` "Tính trên <n> tin"
