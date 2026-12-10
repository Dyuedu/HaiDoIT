# Implementation Plan: Cache response của API thị trường, xóa theo snapshot

**Branch**: `gh-343-cache-response` | **Date**: 2026-11-23 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification từ `specs/343-cache-response/spec.md`

## Summary

Thêm một middleware ASGI thuần giữ response 200 của `GET /api/v1/*` trong RAM. Mỗi request hỏi `version()` của các nguồn; dấu đổi thì xóa cache. Request có `title` hoặc `have` không đi qua cache. Bật bằng `HAIDO_RESPONSE_CACHE=on`, prod bật. Đo lại bằng kịch bản của #342.

## Technical Context

**Language/Version**: Python 3.13, FastAPI 0.162, Starlette, anyio

**Primary Dependencies**: Không thêm.

**Storage**: Không đổi schema. Đọc thêm bảng `haido.snapshots` (một query mỗi request khi cache bật).

**Testing**: `uv run pytest tests/api/test_gh343_cache_response.py` (2 test cần `HAIDO_TEST_DATABASE_URL`).

## Constitution Check

- AC "snapshot đọc được mới nhất" của các route giữ nguyên: kiểm version ở mỗi request.
- Không giữ dữ liệu người dùng gõ (#150 không ghi chức danh; #205 hồ sơ ở trình duyệt).
- AD-7: `version()` chỉ đọc `snapshots`, không đọc `job_*`.
- Mặc định tắt trong mã, prod bật trong compose, như `SOURCE_ENV` (#309).

## Project Structure

```text
haido_api/
├── response_cache.py      # Mới: ResponseStore (LRU theo version), ResponseCache (middleware)
├── main.py                # create_app(response_cache=, cache_max_entries=), đọc HAIDO_RESPONSE_CACHE
├── market_source.py       # Protocol thêm version()
├── fake_market.py         # version() = "fake"
└── stat_market.py         # version() đọc bảng snapshots

deploy/
├── compose.prod.yml       # HAIDO_RESPONSE_CACHE: "on"
└── compose.loadtest.yml   # HAIDO_RESPONSE_CACHE: ${HAIDO_RESPONSE_CACHE:-on}

tests/api/
└── test_gh343_cache_response.py   # Mới

specs/343-cache-response/
└── ket-qua-do.md          # Mới: đo lại
```

Spec cũ cập nhật vì file của chúng bị đụng (ghi một đợt trong `tdd.md`, AC không đổi): #309 (`compose.prod.yml`, `market_source.py`, `fake_market.py`, `stat_market.py`), #342 (`compose.loadtest.yml`), #150 (`main.py`), #205 (`main.py`), #328 (`stat_market.py`, `fake_market.py`, `market_source.py`).

## Complexity Tracking

Không có vi phạm.

**Cập nhật 2026-11-27 (#230)**: các file sau của issue này được #230 sửa thêm, hành vi không đổi: `deploy/compose.loadtest.yml`, `deploy/compose.prod.yml`, `haido_api/fake_market.py`, `haido_api/main.py`, `haido_api/market_source.py`, `haido_api/stat_market.py`. Xem `specs/230-hinh-soi-tin/plan.md`.

## Sửa sau (2026-12-04, #369)

`deploy/compose.loadtest.yml` chỉ đổi dòng chú thích sang `tools/loadtest/README.md`; báo cáo đo tải dời sang `docs/reports/`, lệnh trong báo cáo dùng `tools/loadtest/k6`. Xem `specs/369-gon-goc-repo/`.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `haido_api/fake_market.py` (thêm `language_shares` cho bản giả); `haido_api/market_source.py` (thêm phương thức `language_shares` vào giao diện); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`). Test riêng của issue này (file do issue này thêm) không đổi. Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả); `haido_api/market_source.py` (thêm phương thức `skill_pairs` vào giao diện); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/market_source.py` (thêm phương thức `level_ladder` vào giao diện); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`haido_api/fake_market.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
