# Implementation Plan: Chi tiết thành phố, số thật

**Branch**: `gh-180-chi-tiet-thanh-pho` | **Date**: 2026-12-03 | **Spec**: [spec.md](spec.md)

Phần chung với #180 (route, schema, `build_city_detail`, bản giả, web, tài liệu): xem `specs/180-chi-tiet-thanh-pho/plan.md`.

## Summary

`StatMarket.city_detail` chọn snapshot như `city_shares`, đọc các ô `stat_cells` của thành phố (một truy vấn, cấp `level`, `all`, `entry`), đổi thành `CityCell` rồi gọi `build_city_detail`.

## Project Structure

```text
haido_api/stat_market.py                          # city_detail, docstring
haido_api/city_detail_read.py                     # read_city_cells (trước là _city_cells ở stat_market.py)
deploy/compose.prod.yml, compose.demo.yml, compose.loadtest.yml   # HAIDO_MARKET_SOURCE_CITY_DETAIL: stat
tests/api/test_fr34_city_detail_stat.py           # mới
tests/api/test_ad17_meta_nguon_stat.py            # city-detail vào REAL, seed ô thành phố × all
tests/api/test_*.py, tests/steps/test_*.py        # create_app thêm "city_detail"
```

**Structure Decision**: Không thêm deploy test riêng cho #181: `tests/deploy/test_gh180_*` và `test_gh309_*` đã kiểm nguồn `stat` của khóa này.
