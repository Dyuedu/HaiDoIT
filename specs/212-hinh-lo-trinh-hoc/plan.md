# Implementation Plan: Hình response của lộ trình học và dữ liệu giả

**Branch**: `gh-212-hinh-lo-trinh-hoc` | **Date**: 2026-11-12 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification từ `specs/212-hinh-lo-trinh-hoc/spec.md`

## Summary

Thêm phép thứ tư vào nguồn số liệu thị trường: `learning_path`, route `GET /api/v1/learning-path`. Schema mới ở `haido_api/schemas/learning_path.py` (validator thứ tự FR-22, đếm, tham chiếu). Hàm thuần `haido_api/learning_path.py` áp `have` lên lộ trình (đếm, chặng hiện tại, mã bị bỏ qua) để bản giả và bản thật (#216) dùng chung. Bản giả đọc `haido_api/fixtures/fake_learning_path.json` (đồ thị, lời dẫn, tài nguyên) và lấy tỷ lệ từ `skill_rates` của `fake_market.json`, nên số luôn bằng `/skill-rates`. Web có kiểu TypeScript, hàm dựng query và fixture.

## Technical Context

**Language/Version**: Python 3.13, FastAPI 0.162, Pydantic 2.14; TypeScript, Next.js 16, Vitest

**Primary Dependencies**: Không thêm gói.

**Storage**: Không đổi cơ sở dữ liệu.

**Testing**: `HAIDO_TEST_DATABASE_URL=... uv run pytest -q`; `cd web && npx vitest run tests/fr22-learning-path-fixture.test.ts`

**Constraints**: AD-7 (web không sắp xếp), AD-22 (web không đếm; `have` tối đa 200 mã), AD-17 (số là `Stat`, `meta.cells`), AD-5 (route không tính).

## Constitution Check

- AD-17: tỷ lệ là `Stat`; số tin entry-level ở `meta.cells[entry_cell_id].n`; không số nào đứng riêng.
- AD-7, AD-22: thứ tự và mọi phép đếm ở API.
- Không viết spec vào `_bmad-output/`.

## Project Structure

### Documentation (this feature)

```text
specs/212-hinh-lo-trinh-hoc/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── tasks.md
└── tdd.md
```

### Source Code (repository root)

```text
haido_api/schemas/learning_path.py         (mới; đợt 2: validator foundation_for bắc cầu)
haido_api/learning_path.py                 (mới; đợt 2: PathGraphError, stage_numbers, foundation_targets)
haido_core/vocab/prepared_text.py          (đợt 2, mới: kiểm lời dẫn FR-23 cho #138 dùng lại; đợt 5: chuẩn hóa NFKC, `phần\s+trăm`)
haido_api/fixtures/fake_learning_path.json (mới)
haido_api/market_source.py
haido_api/fake_market.py                   (đợt 2: UnknownCell thay KeyError, quay về trong vai trò, foundation_for bắc cầu)
haido_api/stat_market.py
haido_api/routes/market.py                 (đợt 2: mô tả `have`)
haido_api/fixtures/fake_market.json        (đổi mã sang snake_case, thêm hàng skill_rates)
haido_api/schemas/market.py                (chỉ docstring SkillRateRow.skill)
haido_core/domain/envelope.py             (thêm dấu Ordinal; đợt 2: chỉ miễn khi kiểu đúng là Ordinal / Ordinal | None và giá trị int không âm)
docs/api/openapi.json
docs/api/envelope-meta.md
tests/api/test_fr22_learning_path.py       (mới; đợt 2 sửa test FR-19)
tests/api/test_fr22_learning_path_review.py (đợt 2, mới: quét vai trò × cấp, nhóm, FR-24, trần 200, đồ thị)
tests/api/test_fr22_learning_path_graph.py (đợt 2, mới: chặng, foundation_for bắc cầu, validator)
tests/api/test_fr23_blurbs.py              (đợt 2, mới)
tests/api/test_ad17_ordinal_allowlist.py   (đợt 2, mới)
tests/core/test_fr23_prepared_text.py      (đợt 2, mới; đợt 5: ca NFKC và "phần trăm")
tests/domain/test_ad17_ordinal.py          (đợt 2, mới)
tests/api/test_ad17_routes.py
tests/api/test_ad17_web_fixtures.py
tests/api/test_dat20_stat_market.py
tests/api/test_fr33_city_shares_level.py
tests/steps/test_dat20_api_end_to_end.py
web/lib/learning-path.ts                   (mới)
web/tests/fixtures/learning-path-*.json    (mới; đợt 2: thêm backend.intern, data_engineer-have, ai_ml)
web/tests/fr22-learning-path-fixture.test.ts (mới)
```

**Structure Decision**: Schema ở module riêng vì `schemas/market.py` đã dài và lộ trình có nhiều validator. Chặng là thuộc tính của nút: lọc `have` không đổi thứ tự. Tỷ lệ của lộ trình đọc từ `skill_rates` của bản giả (không chép số) để hai route không thể lệch.

## Complexity Tracking

- `create_app` đòi nguồn cho mọi phép: các test của #2, #93, #163 truyền thêm `learning_path`. Issue cũ chưa có `specs/` mà branch này đụng tới file của chúng (ghi trong mô tả PR): #2, #93, #162, #259, #263 (`stat_market.py`, `envelope.py`, `market_source.py`, `fake_market.json`, test), #140 (`docs/api/envelope-meta.md`), #46 (`tests/api/test_ad17_web_fixtures.py`).
- Cập nhật `specs/144-...`, `specs/163-...`, `specs/205-...` (mục "Thay đổi sau merge" và đợt TDD mới). `main.py` không đổi.
- Đợt 2: `haido_core/domain/envelope.py` còn thuộc #144 (đã có `specs/`): hành vi `Stat` và `MeasureKind` của #144 không đổi.

## Cập nhật 2026-11-15 (đợt 3, gộp main)

- Gộp `origin/main` bằng commit merge; chín xung đột giữ cả hai bên (xem `tdd.md` đợt 3). Thêm `learning_path` vào ba test dựng app của main: `tests/api/test_fr33_city_shares_years.py`, `tests/api/test_fr37_newcomer_roles_stat.py`, `tests/steps/test_gh284_aggregate_vai_tro_moi.py`.
- File đổi thêm: `haido_api/fixtures/fake_market.json` (`skill_rates`), `haido_api/fixtures/fake_learning_path.json` (`spark`, `airflow`, tài nguyên `etl`), `web/tests/fixtures/learning-path-data_engineer.json`, `-have.json`, `docs/api/openapi.json`; test: `tests/api/test_fr22_learning_path.py` (quét 17 vai trò x cấp), `tests/api/test_fr22_learning_path_review.py`, `web/tests/fr22-learning-path-fixture.test.ts` (13 nút).
- Kích thước lộ trình `data_engineer` là 13 nút.

## Thay đổi sau merge (2026-11-25, #217)

`web/lib/learning-path.ts`: kiểm từng kỹ năng, ô và số đếm, link https, đúng vai trò và cấp đã hỏi. Hình response không đổi.

## Thay đổi sau merge (2026-11-25, #217 đợt B: chặng là chủ đề)

`haido_api/schemas/learning_path.py`, `haido_api/learning_path.py` (`Topic`, `topic_stages`, `build_stages`, `apply_have`), `haido_api/fake_market.py`, `haido_api/fixtures/fake_learning_path.json` (`topics`), `web/lib/learning-path.ts`, `web/tests/fixtures/learning-path-*.json`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`. Không đổi bảng hay migration.

**Cập nhật 2026-11-27 (#230)**: các file sau của issue này được #230 sửa thêm, hành vi không đổi: `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/market_source.py`, `haido_api/routes/market.py`, `haido_api/stat_market.py`, `tests/api/test_ad17_ordinal_allowlist.py`, `tests/api/test_ad17_routes.py`, `tests/api/test_ad17_web_fixtures.py`, `tests/api/test_dat20_stat_market.py`, `tests/api/test_fr33_city_shares_level.py`, `tests/api/test_fr33_city_shares_years.py`, `tests/api/test_fr37_newcomer_roles_stat.py`, `tests/steps/test_dat20_api_end_to_end.py`, `tests/steps/test_gh284_aggregate_vai_tro_moi.py`. Xem `specs/230-hinh-soi-tin/plan.md`.

## Đợt #371 (2026-12-05)

Docstring `haido_api/market_source.py`, `haido_api/routes/market.py`, `haido_api/schemas/learning_path.py`, `haido_api/learning_path.py` và `docs/api/envelope-meta.md` bỏ chữ "đã rà soát". Hình response không đổi.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/fake_market.py` (thêm `language_shares` cho bản giả); `haido_api/fixtures/fake_market.json` (thêm khối `language_shares`); `haido_api/market_source.py` (thêm phương thức `language_shares` vào giao diện); `haido_api/routes/market.py` (thêm route `/language-shares`); `haido_api/schemas/market.py` (thêm schema ngoại ngữ); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`); `haido_core/domain/envelope.py` (thêm khóa `language_scanned` của `n_by_measure`). Test riêng của issue này (file do issue này thêm) đổi: `tests/api/test_ad17_ordinal_allowlist.py` (thêm các trường Ordinal của ngoại ngữ (`LanguageBucket.count`, `LanguageSharesData.n`, `LanguageSharesData.n_entry`) vào allowlist). Test dùng chung mà issue này từng đụng và #115 đổi: `tests/api/test_ad17_routes.py` (thêm `/api/v1/language-shares` vào danh sách route và sửa cách lấy mẫu số theo kiểu số); `tests/api/test_ad17_web_fixtures.py` (thêm test fixture web của `language-shares`). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121.

File code: `haido_api/stat_path.py` (kiểm `resources`, `resource_domains`, `not_on_path` ở `ready`/`not_ready`), `haido_api/learning_path.py` (`missing_codes`, `build_stages` ghi `resources`), `haido_api/schemas/learning_path.py` (`ResourceKind`, `ResourceCost`, `PathResource`, `PathSkill.resources`, `LearningPathData.not_on_path`), `haido_api/fixtures/fake_learning_path.json`, `haido_api/fake_market.py`, `haido_api/advisor_service.py` và `haido_core/extract/advisor.py` (lộ trình từ CV dùng cùng hình), `tools/gates/check_gates.py` (cổng FR-24 quét `resources[].title`), `docs/api/envelope-meta.md`, `docs/api/openapi.json`; web: `web/lib/learning-path.ts`, `web/lib/learning-path-view.ts`, `web/lib/advisor-roadmap.ts`, `web/app/components/advisor/skill-panel.tsx`, `web/app/components/advisor/learning-path-screen.tsx`, `web/tests/fixtures/learning-path-*.json`.

File test: `tests/api/test_gh121_tai_lieu_lo_trinh.py` (mới), `tests/api/test_gh371_noi_dung_lo_trinh.py`, `tests/api/test_fr22_learning_path.py`, `tests/api/test_fr22_learning_path_graph.py`, `tests/api/test_fr23_blurbs.py`, `tests/api/test_gh213_order_path.py`, `tests/api/test_gh371_lo_trinh_demo.py`, `tests/tools/test_fr24_loi_dan_khong_so.py`, `web/tests/gh121-tai-lieu-lo-trinh.test.tsx` (mới), `web/tests/fr22-lo-trinh-hoc.test.tsx`.

Lộ trình từ CV (`advisor_service`): nút lấy `resources` của nội dung đã biên soạn khi có; không có thì bài tổng quan Wikipedia (tìm theo tên kỹ năng) cộng tài liệu `learn` miễn phí đã qua `_safe_resource`. `not_on_path` ở đây là kỹ năng core/common của ô mà lộ trình dựng ra không có.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `skill_pairs` và cập nhật `_note`); `haido_api/market_source.py` (thêm phương thức `skill_pairs` vào giao diện); `haido_api/routes/market.py` (thêm route `/skill-pairs`); `haido_api/schemas/market.py` (thêm schema `SkillPairsData`); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`); `haido_core/domain/envelope.py` (`pair_share` là loại tỷ lệ có mẫu `skill_count`) | file test: `tests/api/test_ad17_ordinal_allowlist.py` (thêm `SkillPair.count`, `SkillPairsData.n`, `SkillPairsData.n_entry` vào danh sách Ordinal); `tests/api/test_ad17_routes.py` (thêm `/api/v1/skill-pairs` vào danh sách route và mẫu cỡ riêng của `pair_share`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117, fixture web): #117 sửa thêm file test mà issue này từng đụng: `tests/api/test_ad17_web_fixtures.py` (thêm bốn ca `skill-pairs` so fixture của web với response của API giả; các ca cũ không đổi). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `level_ladder`); `haido_api/market_source.py` (thêm phương thức `level_ladder` vào giao diện); `haido_api/routes/market.py` (thêm route `/level-ladder`); `haido_api/schemas/market.py` (thêm schema `LevelLadderData` và `RISE_LIMIT`); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`); `tests/api/test_ad17_ordinal_allowlist.py` (thêm `LadderLevel.count`, `LadderLevel.n_scanned`, `LevelLadderData.n_total`); `tests/api/test_ad17_routes.py` (thêm `/api/v1/level-ladder` vào danh sách route và yêu cầu AD-17); `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `level-ladder`; các ca cũ không đổi). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `haido_core/domain/envelope.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
