# TDD: chi tiết thành phố, số thật (#181)

Phần chung (lệnh, RED, GREEN, mutation, các issue cũ): xem `specs/180-chi-tiet-thanh-pho/tdd.md`; #180 và #181 làm chung một nhánh và một lượt test.

Lệnh riêng của #181 (cần Postgres thật):

```text
uv run pytest tests/api/test_fr34_city_detail_stat.py tests/api/test_ad17_meta_nguon_stat.py -q
```

## Các hành vi (`tests/api/test_fr34_city_detail_stat.py`)

1. Dựng response từ `stat_cells`: vai trò, ô, meta (nguồn, θ, `seniority_mix`).
2. AC 2: vai trò dưới 30 là `low_sample_shown`, có `value`.
3. Thứ tự `n` giảm dần rồi mã, hòa theo mã.
4. AC 1: cùng snapshot với `city-shares`, kể cả khi snapshot mới thiếu hàng của cấp; snapshot `open` bị bỏ.
5. `entry_share` tính trên ô mọi cấp khi lọc `entry`; `null_data` khi `n` mọi cấp dưới 30.
6. Kiểu làm việc: cộng bằng 1, không ghi không là onsite; dưới 30 tin có ghi thì ba kiểu ẩn; bốn cột NULL là `not_measured`; lọc vai trò đổi ô; mốc số năm.
7. Lỗi: chưa có snapshot (404 không ngày), thành phố hoặc vai trò không có tin (404 kèm ngày), mã lạ (422).
8. AD-7: SQL chỉ `stat_*` và `snapshots`, không `job_*`, `count(`, `sum(`, `avg(`, `group by`.

## RED

Cùng lượt với #180 (2026-12-03, trước khi viết code): 14 test của `test_fr34_city_detail_stat.py` đỏ vì route chưa có (404 `not_found`); `test_ad17_meta_nguon_stat.py` 2 đỏ.

## GREEN

`test_fr34_city_detail_stat.py` 14 passed ngoài các test của lượt #180; kết quả toàn bộ ở `specs/180-chi-tiet-thanh-pho/tdd.md`. Hai lần sửa test (không sửa hành vi): vai trò thêm vào thì ô tổng phải cộng đủ (`_grow`), và test cùng snapshot với `city-shares` cần ô `vn` để `city-shares` trả 200.

## Mutation

Mutant 1 (chọn snapshot theo cấp `all`), 2 (`entry_share` theo cấp lọc), 3 (cỡ mẫu là `n`) và 5 (`display` theo `n` thành phố) của `specs/180-chi-tiet-thanh-pho/tdd.md` đều do test của file này hoặc của #180 bắt; bản gốc được khôi phục và so bằng `cmp`.

## Đợt review (2026-12-03)

Chi tiết RED, GREEN và mutation ở `specs/180-chi-tiet-thanh-pho/tdd.md` (mục "Đợt review (2026-12-03)"). Riêng #181 (`test_fr34_city_detail_stat.py`):

- Hành vi: `read_city_cells` chuyển sang `haido_api/city_detail_read.py` và không còn kiểm NULL; `build_city_detail` kiểm NULL một phần chỉ ở ô `work_model` đang đọc (500), ô vai trò khác không làm hỏng trang; thiếu ô mọi cấp hoặc ô `entry` thì `entry_share` là `null_data` (kể cả `level=all` không có ô entry); ô entry nhiều hơn ô mọi cấp vẫn 500; `note` luôn có và `mostly_unstated`.
- Test thêm: snapshot thiếu `stat_sources` bị bỏ; snapshot mới có ô entry nhưng không có `stat_city_shares` thì lấy snapshot cũ như `city-shares`; `display` của dòng qa bằng `city-shares`; ô tổng đo, ô vai trò NULL cả bốn, `role=` đặt là `not_measured`.
- RED: 7 test của file này đỏ trước khi sửa code (note luôn có ×3 test cũ đổi kỳ vọng, NULL một phần ×2, ô thiếu ×2). GREEN: 63 passed cùng hai file khác. Mutant 3, 4 và 4b của #180 do file này bắt.

## Đợt #371 (2026-12-05)

Lý do: #371 (DEC-14) bỏ bước giảng viên rà soát nội dung lộ trình và sửa các file chung với issue này. Hành vi và AC của issue này không đổi. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt #234 (2026-12-05)

Lý do: `StatMarket.posting_check` có số thật; sửa chú thích và mô tả 503 ở file chung (`haido_api/stat_market.py`, `routes/market.py`, `market_source.py`, compose) và cổng FR-22. Hành vi và AC của issue này không đổi, nên không có RED mới. Toàn bộ test cũ vẫn xanh (kết quả ở `specs/234-soi-tin-that/tdd.md`).
