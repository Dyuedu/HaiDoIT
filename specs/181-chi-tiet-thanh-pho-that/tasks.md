# Tasks: Chi tiết thành phố, số thật

**Input**: `specs/181-chi-tiet-thanh-pho-that/`; phần chung xem `specs/180-chi-tiet-thanh-pho/tasks.md`.

## Phase 1: Test

- [x] T001 `tests/api/test_fr34_city_detail_stat.py`: số thật, mẫu nhỏ, thứ tự, cùng snapshot với `city-shares` (kể cả snapshot mới thiếu cấp), `entry_share`, kiểu làm việc (đủ mẫu, dưới ngưỡng, NULL, lọc vai trò), mốc số năm, lỗi, AD-7
- [x] T002 `tests/api/test_ad17_meta_nguon_stat.py`: `city-detail` vào REAL
- [x] T003 Chạy RED, ghi `tdd.md`

## Phase 2: Implementation

- [x] T004 `StatMarket.city_detail` trong `haido_api/stat_market.py`; `read_city_cells` (trước là `_city_cells`) chuyển sang `haido_api/city_detail_read.py` ở đợt review
- [x] T005 `deploy/compose.*.yml`; `create_app` ở các test cũ
- [x] T006 Mutation: chọn snapshot sai cấp, `entry_share` theo cấp lọc, cỡ mẫu `n` thay vì số tin có ghi
- [x] T007 Đợt review 2026-12-03: kiểm NULL một phần chỉ ở ô đang đọc, ô thiếu không 500, test snapshot thiếu `stat_sources`, snapshot mới không có `stat_city_shares`, `display` bằng `city-shares`, cấp `all` không có ô entry