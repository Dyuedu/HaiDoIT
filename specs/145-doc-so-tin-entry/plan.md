# Implementation Plan: Đọc số tin entry-level của mỗi vai trò từ cơ cấu cấp bậc toàn quốc

**Branch**: `gh-145-146-so-nguoi-moi` | **Date**: 2026-11-12 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification từ `specs/145-doc-so-tin-entry/spec.md`

## Summary

Thêm hàm `_national_cells(conn, day, level)` vào `haido_api/stat_market.py`: một câu `SELECT` trên `stat_cells` lấy `role`, `n`, `seniority_mix` của ô `vn` ở một cấp lọc. `StatMarket.newcomer_roles` (#146) gọi hàm này hai lần (`all`, `entry`) trên snapshot do `_latest_readable(conn, "entry")` chọn.

## Technical Context

**Language/Version**: Python 3.13, SQLAlchemy 2, FastAPI

**Primary Dependencies**: Không thêm gói.

**Storage**: Đọc `haido.stat_cells`, `haido.snapshots`, `haido.stat_city_shares`, `haido.stat_sources`. Không đổi schema.

**Testing**: `HAIDO_TEST_DATABASE_URL=… uv run pytest tests/api/test_fr37_newcomer_roles_stat.py -q`

**Constraints**: AD-7 (API không tổng hợp trên `job_*`), AD-5 (route không tính).

## Constitution Check

- AD-7: chỉ đọc `stat_*`; test ghi lại SQL và cổng AD-7 kiểm.
- AD-10: nhóm `entry` lấy từ `level_groups` của config.

## Project Structure

```text
haido_api/stat_market.py                     # _national_cells, hằng ENTRY
tests/api/test_fr37_newcomer_roles_stat.py   # test mới (chung với #146)
```

**Structure Decision**: Không thêm module đọc riêng. `stat_market.py` đã giữ mọi phép đọc `stat_*` của API; thêm một hàm cùng kiểu `_cells`.

## Ghi chú 2026-11-13 (#148)

`haido_api/stat_market.py` và `tests/api/test_fr37_newcomer_roles_stat.py` được sửa bởi #148 và #146: thêm bảo vệ entry > n (`RuntimeError`) và các test thứ tự, ô hỏng. Phép đọc của #145 (`_national_cells`) không đổi; không AC nào của #145 đổi.

## Ghi chú 2026-11-15 (gộp main vào #212)

`tests/api/test_fr37_newcomer_roles_stat.py`: lời dựng `create_app` thêm `"learning_path": fake`. `haido_api/stat_market.py` thêm `learning_path` (ném `UnknownCell`, chờ #216), `newcomer_roles` giữ nguyên.

**Cập nhật 2026-11-27 (#230)**: các file sau của issue này được #230 sửa thêm, hành vi không đổi: `deploy/compose.prod.yml`, `docs/api/envelope-meta.md`, `haido_api/stat_market.py`, `tests/api/test_fr37_newcomer_roles_stat.py`. Xem `specs/230-hinh-soi-tin/plan.md`.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`). Test riêng của issue này (file do issue này thêm) không đổi. Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
