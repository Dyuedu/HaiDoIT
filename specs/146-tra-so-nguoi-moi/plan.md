# Implementation Plan: Trả số tin entry-level, tỷ lệ và n của mỗi vai trò

**Branch**: `gh-145-146-so-nguoi-moi` | **Date**: 2026-11-12 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification từ `specs/146-tra-so-nguoi-moi/spec.md`

## Summary

Thay bản giữ chỗ `StatMarket.newcomer_roles` (luôn 404) bằng bản thật: chọn snapshot theo `_latest_readable(conn, "entry")`, đọc hai lớp ô bằng `_national_cells` (#145), dựng một dòng cho mỗi vai trò của config, tính `share` qua `suppression_for`, sắp thứ tự như bản giả, dựng `meta` như `city_shares`. Bật nguồn `stat` cho phép này ở `deploy/compose.prod.yml`.

## Technical Context

**Language/Version**: Python 3.13, FastAPI, Pydantic 2, SQLAlchemy 2

**Storage**: Không đổi.

**Testing**: `HAIDO_TEST_DATABASE_URL=… uv run pytest tests/api/test_fr37_newcomer_roles_stat.py tests/deploy/test_gh146_nguoi_moi_doc_snapshot_that.py -q`

**Constraints**: AD-17 (số ở `Stat` hoặc `meta.cells`), AD-7, AD-22 (web không sắp xếp lại).

## Constitution Check

- AD-17: `display` chỉ do `suppression_for`; số đếm là `n` của ô.
- AD-10: `min_sample`, nhóm `entry`, danh sách vai trò lấy từ config.

## Project Structure

```text
haido_api/stat_market.py                               # StatMarket.newcomer_roles, _cell_meta
deploy/compose.prod.yml                                # HAIDO_MARKET_SOURCE_NEWCOMER_ROLES: stat
docs/api/envelope-meta.md                              # bảng nguồn: newcomer-roles có bản thật
tests/api/test_fr37_newcomer_roles_stat.py             # test mới (chung với #145)
tests/deploy/test_gh146_nguoi_moi_doc_snapshot_that.py # test mới
specs/144-hinh-nguoi-moi/                              # cạnh biên "stat trả 404" không còn đúng: thêm đợt TDD
```

**Structure Decision**: Không gom phần dựng `meta` chung với `city_shares` thành hàm riêng trong lượt này; hai chỗ giống nhau sáu dòng, gom lại sẽ đụng code của #93, #163, #280 mà không đổi hành vi.

## Cập nhật 2026-11-13 (#148)

`haido_api/stat_market.py`: trong vòng lặp vai trò của `newcomer_roles`, trước khi tính `share`, nếu `entry_n > total_n` thì `RuntimeError` nêu vai trò, số entry và n. File test thêm: `tests/api/test_fr37_newcomer_roles_stat.py` (bốn test `test_fr37_ad17_o_hong_*`, một test thứ tự). Lý do: tỷ lệ lớn hơn 1 làm `Stat` ném `ValidationError` (500 `invalid_response`, không nêu vai trò), và ở vai trò dưới ngưỡng thì không ai bắt.

## Ghi chú 2026-11-15 (gộp main vào #212)

`tests/api/test_fr37_newcomer_roles_stat.py`: lời dựng `create_app` thêm `"learning_path": fake`. `haido_api/stat_market.py` thêm `learning_path` (ném `UnknownCell`, chờ #216), `newcomer_roles` giữ nguyên.

**Cập nhật 2026-11-27 (#230)**: các file sau của issue này được #230 sửa thêm, hành vi không đổi: `deploy/compose.prod.yml`, `docs/api/envelope-meta.md`, `haido_api/fake_market.py`, `haido_api/stat_market.py`, `tests/api/test_fr37_newcomer_roles_stat.py`. Xem `specs/230-hinh-soi-tin/plan.md`.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/fake_market.py` (thêm `language_shares` cho bản giả); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`); `haido_core/domain/envelope.py` (thêm khóa `language_scanned` của `n_by_measure`). Test riêng của issue này (file do issue này thêm) không đổi. Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`); `haido_core/domain/envelope.py` (`pair_share` là loại tỷ lệ có mẫu `skill_count`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/stat_market.py`, `haido_core/domain/envelope.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
