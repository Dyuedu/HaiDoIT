# Implementation Plan: Production không bao giờ phục vụ fixture giả của thị trường

**Branch**: `gh-309-prod-khong-doc-du-lieu-gia` | **Date**: 2026-11-17 | **Spec**: [spec.md](spec.md)

## Summary

Đặt `stat` cho hai biến còn thiếu trong compose.prod và thêm test đọc `SOURCE_ENV` để mọi phép sau này phải có dòng `stat`.

## Technical Context

Python 3.13, pytest, PyYAML (đã có trong test deploy của #146, #166). Không đổi mã API, không đổi DB.

## File sẽ sửa

| File | Việc |
|---|---|
| `deploy/compose.prod.yml` | Thêm `HAIDO_MARKET_SOURCE_SKILL_RATES: stat`, `HAIDO_MARKET_SOURCE_LEARNING_PATH: stat` |
| `tests/deploy/test_gh309_prod_khong_doc_du_lieu_gia.py` | Test mới (FR-001, FR-002, FR-003) |
| `docs/api/envelope-meta.md` | Bảng nguồn: prod đặt `stat` cho mọi phép; sửa dòng `skill_roles` đã cũ ("chưa compose nào đặt") |

## Issue cũ có file bị đụng

- `deploy/compose.prod.yml`: #1, #162 (chưa có `specs/`), #262, #273, #146, #166 (có `specs/`, thêm đợt tdd).
- `docs/api/envelope-meta.md`: nhiều issue; chỉ bảng nguồn đổi, không đổi hình response.

**Cập nhật 2026-11-27 (#230)**: các file sau của issue này được #230 sửa thêm, hành vi không đổi: `deploy/compose.prod.yml`, `docs/api/envelope-meta.md`. Xem `specs/230-hinh-soi-tin/plan.md`.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `haido_api/fixtures/fake_market.json` (thêm khối `language_shares`); `haido_api/routes/market.py` (thêm route `/language-shares`). Test riêng của issue này (file do issue này thêm) không đổi. Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `haido_api/fixtures/fake_market.json` (thêm khóa `skill_pairs` và cập nhật `_note`); `haido_api/routes/market.py` (thêm route `/skill-pairs`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `haido_api/fixtures/fake_market.json` (thêm khóa `level_ladder`); `haido_api/routes/market.py` (thêm route `/level-ladder`). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/envelope-meta.md`, `haido_api/fixtures/fake_market.json`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
