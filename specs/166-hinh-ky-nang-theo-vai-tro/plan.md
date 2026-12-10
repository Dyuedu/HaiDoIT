# Implementation Plan: Hình response của một kỹ năng qua các vai trò và dữ liệu giả

**Branch**: `gh-166-hinh-ky-nang-theo-vai-tro` | **Date**: 2026-11-17 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification từ `specs/166-hinh-ky-nang-theo-vai-tro/spec.md`

## Summary

Thêm phép thứ năm vào nguồn số liệu thị trường: `skill_roles`, route `GET /api/v1/skill-roles?skill=`. Schema `SkillLabel`, `SkillRoleRow`, `SkillRolesData` ở `haido_api/schemas/market.py` (validator thứ tự, `mentioned`, `level`, `cell_id`, và `check_against_meta` cho thứ tự dòng `null_data`). Bản giả đọc mục `skill_roles` của `fake_market.json` (`entry[vai trò]` và `mentions_all_levels` theo kỹ năng; số tin của ô và `skill_count` lấy từ ô `vn.<role>.entry` đã có). `StatMarket` giữ chỗ đến #168. Web có kiểu, hàm gọi API và năm fixture để #169 dựng màn.

Đợt 2 (2026-11-17, theo review): cỡ mẫu của `skill_rate` là `n_by_measure.skill_count` (hàm chung `sample_n` ở `haido_core/domain/envelope.py`, dùng ở `Envelope`, bản giả và schema); `Envelope` gọi `data.check_against_meta(meta)` nếu `data` có; `mentioned` theo `mentions_all_levels`; `data.level`; compose prod đặt `stat`; bộ chốt chống lệch fixture và config.

## Technical Context

**Language/Version**: Python 3.13, FastAPI, Pydantic 2; TypeScript, Next.js, Vitest

**Primary Dependencies**: Không thêm gói.

**Storage**: Không đổi cơ sở dữ liệu.

**Testing**: `HAIDO_TEST_DATABASE_URL=... uv run pytest -q`; `cd web && npx vitest run tests/fr09-skill-roles-fixture.test.ts`

**Constraints**: AD-17 (số là `Stat`, `meta.cells`), AD-22 (web không sắp xếp, không suy `mentioned`), AD-5 (route không tính), DEC-6 (không chữ số trong câu).

## Constitution Check

- AD-17: tỷ lệ là `Stat`; n ở `meta.cells`; không số nào đứng riêng.
- AD-22: thứ tự và `mentioned` ở API.
- Không viết spec vào `_bmad-output/`.

## Project Structure

### Documentation (this feature)

```text
specs/166-hinh-ky-nang-theo-vai-tro/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── tasks.md
└── tdd.md
```

### Source Code (repository root)

```text
haido_api/schemas/market.py           (SkillLabel, SkillRoleRow, SkillRolesData)
haido_api/market_source.py            (UnknownSkill, MarketReadModel.skill_roles)
haido_api/errors.py                   (handler 404 unknown_skill)
haido_api/routes/market.py            (SOURCE_ENV skill_roles, route /skill-roles, kiểm bộ từ vựng)
haido_api/fake_market.py              (FakeMarket.skill_roles)
haido_api/fixtures/fake_market.json   (mục skill_roles: python, figma, abap, sap, machine_learning; đợt 2: vn.game.entry skill_count 12)
haido_api/stat_market.py              (StatMarket.skill_roles: unknown_cell đến #168; từ #168 đọc số thật)
haido_core/domain/envelope.py         (đợt 2: SKILL_COUNT, sample_n, hook check_against_meta)
deploy/compose.prod.yml               (đợt 2: HAIDO_MARKET_SOURCE_SKILL_ROLES: stat)
haido_core/vocab/skills.py            (find_seed_skill)
docs/api/openapi.json, docs/api/envelope-meta.md
web/lib/skill-roles.ts                (mới; đợt 2: rowN theo skill_count, level, invalid_query không thử lại)
web/tests/fixtures/skill-roles-{python,figma,abap,sap,machine_learning}.json (mới), newcomer-roles.json (đợt 2: ô game đổi skill_count)
web/tests/fr09-skill-roles-fixture.test.ts (mới)
tests/api/test_fr09_skill_roles.py    (mới)
tests/api/test_ad17_routes.py, test_ad17_web_fixtures.py   (route mới, fixture web; đợt 2: n của skill_rate theo skill_count)
tests/domain/test_ad17_envelope.py    (đợt 2: cỡ mẫu skill_rate, hook check_against_meta)
tests/deploy/test_gh166_ky_nang_vai_tro_doc_snapshot_that.py (đợt 2, mới: prod stat, local fake)
tests/api/test_dat20_stat_market.py, test_fr33_city_shares_level.py, test_fr33_city_shares_years.py,
tests/api/test_fr37_newcomer_roles_stat.py, tests/steps/test_dat20_api_end_to_end.py,
tests/steps/test_gh284_aggregate_vai_tro_moi.py            (create_app đòi thêm nguồn skill_roles)
```

**Structure Decision**: Cùng khuôn với `newcomer_roles` (#144) và `learning_path` (#212): một phép trong `MarketReadModel`, một mục `SOURCE_ENV`, một route, một mục fixture; không cơ chế song song.

## Ghi chú 2026-11-23 (#278)

`haido_core/vocab/skills.py` (liệt kê ở trên với `find_seed_skill`) đổi ở #278: thêm `ExcludedSkill`, `ExclusionList`, `parse_exclusions`, `load_exclusions`, và `load_vocabulary` từ chối mã ghép có phần không nằm trong cụm. `find_seed_skill` không đổi. Từ vựng lớn lên 265 mã nên `web/tests/fixtures/skills.json` được sinh lại. Chi tiết: `specs/278-ma-ky-nang-thuong-gap/`.

**Cập nhật 2026-11-27 (#230)**: các file sau của issue này được #230 sửa thêm, hành vi không đổi: `deploy/compose.prod.yml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/errors.py`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/market_source.py`, `haido_api/routes/market.py`, `haido_api/stat_market.py`, `tests/api/test_ad17_routes.py`, `tests/api/test_ad17_web_fixtures.py`, `tests/api/test_dat20_stat_market.py`, `tests/api/test_fr33_city_shares_level.py`, `tests/api/test_fr33_city_shares_years.py`, `tests/api/test_fr37_newcomer_roles_stat.py`, `tests/steps/test_dat20_api_end_to_end.py`, `tests/steps/test_gh284_aggregate_vai_tro_moi.py`. Xem `specs/230-hinh-soi-tin/plan.md`.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/fake_market.py` (thêm `language_shares` cho bản giả); `haido_api/fixtures/fake_market.json` (thêm khối `language_shares`); `haido_api/market_source.py` (thêm phương thức `language_shares` vào giao diện); `haido_api/routes/market.py` (thêm route `/language-shares`); `haido_api/schemas/market.py` (thêm schema ngoại ngữ); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`); `haido_core/domain/envelope.py` (thêm khóa `language_scanned` của `n_by_measure`). Test riêng của issue này (file do issue này thêm) không đổi. Test dùng chung mà issue này từng đụng và #115 đổi: `tests/api/test_ad17_routes.py` (thêm `/api/v1/language-shares` vào danh sách route và sửa cách lấy mẫu số theo kiểu số); `tests/api/test_ad17_web_fixtures.py` (thêm test fixture web của `language-shares`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `skill_pairs` và cập nhật `_note`); `haido_api/market_source.py` (thêm phương thức `skill_pairs` vào giao diện); `haido_api/routes/market.py` (thêm route `/skill-pairs`); `haido_api/schemas/market.py` (thêm schema `SkillPairsData`); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`); `haido_core/domain/envelope.py` (`pair_share` là loại tỷ lệ có mẫu `skill_count`) | file test: `tests/api/test_ad17_routes.py` (thêm `/api/v1/skill-pairs` vào danh sách route và mẫu cỡ riêng của `pair_share`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117, fixture web): #117 sửa thêm file test mà issue này từng đụng: `tests/api/test_ad17_web_fixtures.py` (thêm bốn ca `skill-pairs` so fixture của web với response của API giả; các ca cũ không đổi). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `level_ladder`); `haido_api/market_source.py` (thêm phương thức `level_ladder` vào giao diện); `haido_api/routes/market.py` (thêm route `/level-ladder`); `haido_api/schemas/market.py` (thêm schema `LevelLadderData` và `RISE_LIMIT`); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`); `tests/api/test_ad17_routes.py` (thêm `/api/v1/level-ladder` vào danh sách route và yêu cầu AD-17); `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `level-ladder`; các ca cũ không đổi). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `haido_core/domain/envelope.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
