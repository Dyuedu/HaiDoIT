# Implementation Plan: Lọc bản đồ theo cấp bậc

**Branch**: `gh-163-loc-ban-do-theo-cap-bac` | **Date**: 2026-11-11 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/163-loc-ban-do-theo-cap-bac/spec.md`

## Summary

Danh sách cấp lọc và nhóm `entry` nằm trong `config/rules.toml` (#134). Bước `aggregate` ghi thêm, cho mỗi cấp lọc, tỷ trọng thành phố và ô; `stat_city_shares` có thêm cột `seniority` trong khóa (migration 0005). `GET /api/v1/city-shares` nhận `level` tùy chọn và trả `data.level`. Web thêm bộ chọn cấp bậc, mặc định `entry`, đổi cấp thì gọi lại API và bỏ response muộn theo cùng mẫu đổi vai trò.

## Technical Context

**Language/Version**: Python 3.13 (core, API), TypeScript 5 với Next.js 16 và React 19 (web)

**Primary Dependencies**: SQLAlchemy, Alembic, FastAPI, Pydantic; Vitest và Testing Library cho web. Không thêm gói.

**Storage**: PostgreSQL, schema `haido`. Một migration mới: thêm `seniority` vào khóa của `stat_city_shares`.

**Testing**: `uv run pytest <file> -q` cho từng file (Postgres: `HAIDO_TEST_DATABASE_URL=postgresql+psycopg://haido:haido_local@127.0.0.1:5433/haido_test`); `npm --prefix web run test` cho web.

**Target Platform**: bước đêm trên VPS, API FastAPI, web Next.js

**Project Type**: web-service và web app (pipeline, API, web)

**Performance Goals**: số lần hỏi `ClusterPopulation` vẫn là (vai trò × phạm vi × cấp thô); cấp nhóm cộng từ cấp thô, không hỏi thêm.

**Constraints**: một transaction; cửa sổ 60 ngày, cụm (#100), nguồn bị loại (#263), `stat_sources` (#259) giữ nguyên. `min_sample`, θ, coverage notes không đổi (#260). Mẫu nhỏ do `suppression_for` quyết theo n của ô (thành phố, vai trò, cấp). Không sửa `_bmad-output/`, `scraper/`, `haido_core/domain/classify.py`, `.github/workflows/deploy.yml`. Hợp đồng API tương thích ngược khi không gửi `level`.

**Scale/Scope**: 11 vai trò (cả `all`) × 9 cấp lọc × 6 phạm vi = 594 ô, 495 dòng tỷ trọng mỗi snapshot.

## Constitution Check

- AD-5, AD-7: API đọc `stat_*` theo khóa, không cộng lại từ bảng tin; web không tự tính số, không so n với ngưỡng.
- AD-10: danh sách cấp và nhóm nằm trong `config/rules.toml`, thiếu khóa thì lỗi tiếng Việt, tăng `config_version`.
- AD-17: số vẫn là `Stat` với `display` do `suppression_for` quyết.
- AD-25: một head Alembic; migration có `downgrade`.
- Test đặt tên có mã FR hoặc AD; test mới phải đỏ trước khi có code.
- Task #164 (tỷ trọng remote/hybrid) nằm ngoài phạm vi.

## Project Structure

### Documentation (this feature)

```text
specs/163-loc-ban-do-theo-cap-bac/
├── plan.md
├── research.md
├── data-model.md
├── spec.md
├── tasks.md
└── tdd.md
```

### Source Code (repository root)

```text
config/rules.toml
haido_core/config.py
haido_core/domain/aggregate.py
haido_core/steps/aggregate.py
haido_core/db/snapshot_store.py
haido_core/db/tables.py
haido_core/db/migrations/versions/0005_haido_city_share_level.py
haido_api/schemas/market.py
haido_api/market_source.py
haido_api/routes/market.py
haido_api/stat_market.py  (chọn snapshot theo cấp, F1)
haido_api/fake_market.py
haido_api/fixtures/fake_market.json
docs/api/openapi.json
docs/api/envelope-meta.md
web/lib/labels.ts
web/lib/city-shares.ts
web/lib/city-shares-view.ts
web/app/components/map/map-screen.tsx
web/app/components/map/level-chips.tsx
web/tests/fixtures/city-shares-*.json
tests/core/test_ad10_rules_config.py
tests/domain/test_fr33_aggregate_level.py
tests/db/test_fr33_stat_city_shares_level.py
tests/db/test_dat20_stat_tables.py
tests/steps/test_fr33_aggregate_level_step.py
tests/steps/test_dat20_aggregate_step.py
tests/api/test_fr33_city_shares_level.py
tests/api/test_ad17_routes.py
tests/api/test_ad17_web_fixtures.py
tests/api/test_dat20_stat_market.py
tests/deploy/test_gh163_bo_loc_cap_bac_khop_config.py
web/tests/fr33-level-filter.test.tsx
web/tests/fr33-map-screen.test.tsx
web/tests/ad17-city-shares-client.test.ts
web/tests/helpers/fetch.ts
web/tests/fixtures/envelopes.ts
```

**Structure Decision**: Hàm thuần ở `haido_core/domain/aggregate.py` nhận danh sách cấp lọc và nhóm; bước `aggregate` đọc chúng từ `RulesConfig`. Route chỉ chuyển `level` cho nguồn (AD-5); `StatMarket` đọc theo khóa (role, level). Web giữ nhãn ở `labels.ts`, không đọc config lúc chạy; test đối chiếu `labels.ts` với `config/rules.toml`.

## Quyết định thiết kế

- Mã cấp lọc: `all`, `entry` (nhóm), `intern`, `fresher`, `junior`, `mid`, `senior`, `lead`, `unknown`. Cấp nhóm và cấp đơn dùng chung cột `seniority`.
- Mã ô theo cấp: `<scope>.<role>.<level>`; cấp `all` giữ `<scope>.<role>` nên response cũ không đổi mã ô.
- `level` thiếu ở route nghĩa là `all`. Web luôn gửi `level`.
- Tham số `level` của route là `Literal` dựng từ config lúc import, nên OpenAPI liệt kê enum và giá trị lạ đi qua trình xử lý 422 chuẩn.
- `data.level` trả lại cấp đã dùng để web đối chiếu như đã đối chiếu `data.role`.
- Vai trò × cấp có n toàn quốc bằng 0 thì `unknown_cell` (như vai trò không có tin).
- Mẫu mặc định `entry` là hằng `DEFAULT_LEVEL` của web (web không đọc config).

## Complexity Tracking

Không có vi phạm cần biện minh.

## Thay đổi sau merge (2026-11-12, #212)

#212 (hình response lộ trình học) sửa các file dùng chung với issue này, qua hai đợt (đợt 2 là sửa theo review). Hành vi của issue này không đổi.

- `haido_api/market_source.py`, `fake_market.py`, `stat_market.py`, `routes/market.py`: thêm phép `learning_path` và biến chọn nguồn `HAIDO_MARKET_SOURCE_LEARNING_PATH`; `create_app` đòi nguồn cho phép này (do `SOURCE_ENV` ở `routes/market.py`). `main.py` không đổi.
- `haido_api/fixtures/fake_market.json`: mã trong `skill_rates` đổi sang snake_case, thêm và đổi hàng `skill_rates` (đợt 2: `data_engineer/entry` về `vn.data_engineer`, thêm `backend/intern`). Không đụng `cells` hay `newcomer_roles`.
- `docs/api/openapi.json`, `docs/api/envelope-meta.md`: thêm route `learning-path` và ngoại lệ `Ordinal`.
- `tests/api/test_ad17_routes.py`, `test_ad17_web_fixtures.py`, `test_dat20_stat_market.py`, `test_fr33_city_shares_level.py`, `tests/steps/test_dat20_api_end_to_end.py`: thêm nguồn `learning_path` vào các lời gọi `create_app`, thêm route vào `SAMPLE_QUERY` và danh sách yêu cầu của test `display`.

## Cập nhật 2026-11-13 theo #293

`level-chips.tsx` bị xóa; ô Cấp bậc là `FilterSelect` (`filter-select.tsx`) dựng trong `map-screen.tsx` với `LEVEL_OPTIONS`, dòng chú thích "Mới vào nghề gồm Intern, Fresher và Junior." là prop `note` nối `aria-describedby`. `web/tests/fr33-level-filter.test.tsx`, `web/tests/fr33-map-screen.test.tsx` và `tests/deploy/test_gh163_bo_loc_cap_bac_khop_config.py` đổi theo. Xem `specs/293-bo-loc-dropdown/`.

## Ghi chú 2026-11-13 (#148)

`haido_api/stat_market.py` thêm bảo vệ entry > n trong `newcomer_roles`. Phần `city_shares` của #163 không đổi; không AC nào của #163 đổi.

## Ghi chú 2026-11-15 (gộp main vào #212)

Gộp main vào nhánh #212: `haido_api/fixtures/fake_market.json` (`skill_rates`: `pandas`, `spark`, `airflow` trở lại, thêm hai hàng null_data ở `data_engineer/entry`) đổi; `cells`, `city_shares`, `newcomer_roles` không đổi. Không AC nào của issue này đổi.


## Cập nhật 2026-11-16 theo #101

File của issue này bị sửa: `haido_core/steps/aggregate.py`, `haido_core/db/snapshot_store.py` (`replace_stats` bắt buộc nhận `skill_rates`), `haido_core/db/tables.py`; ô theo nhóm cấp được dùng lại để tính tỷ lệ kỹ năng nhưng cách lọc cấp không đổi.

`tests/db/test_fr33_stat_city_shares_level.py` đổi kỳ vọng head Alembic từ 0008 sang 0009. Hành vi và AC của issue này không đổi. Xem `specs/101-ty-le-ky-nang/`.

**Cập nhật 2026-11-27 (#230)**: các file sau của issue này được #230 sửa thêm, hành vi không đổi: `config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/market_source.py`, `haido_api/routes/market.py`, `haido_api/stat_market.py`, `haido_core/config.py`, `tests/api/test_ad17_routes.py`, `tests/api/test_ad17_web_fixtures.py`, `tests/api/test_dat20_stat_market.py`, `tests/api/test_fr33_city_shares_level.py`, `tests/core/test_ad10_rules_config.py`, `tests/steps/test_dat20_api_end_to_end.py`. Xem `specs/230-hinh-soi-tin/plan.md`.

## Sửa sau (2026-12-04, #362, #363)

`deploy.yml` chép thêm file của lake lên VPS. Bộ lọc cấp bậc không đổi. Xem `specs/362-minio-lake/`, `specs/363-bronze-parquet/`.

## Sửa sau (2026-12-04, #369)

`tools/gates/check_gates.py`: gate AD-1 bỏ hai luật về `haido_pipeline` (package rỗng đã xóa); bỏ `_bmad-output` khỏi danh sách thư mục bỏ qua của AD-2. Luật cho `haido_core`, `haido_api`, `web` không đổi. Xem `specs/369-gon-goc-repo/`.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/fake_market.py` (thêm `language_shares` cho bản giả); `haido_api/fixtures/fake_market.json` (thêm khối `language_shares`); `haido_api/market_source.py` (thêm phương thức `language_shares` vào giao diện); `haido_api/routes/market.py` (thêm route `/language-shares`); `haido_api/schemas/market.py` (thêm schema ngoại ngữ); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`); `haido_core/config.py` (đọc mục `[languages]` vào `ClassifyConfig`); `haido_core/db/snapshot_store.py` (ghi và đọc `stat_language_shares`, đọc cột `languages`); `haido_core/db/tables.py` (thêm cột `job_posting_facts.languages` và bảng `stat_language_shares`); `haido_core/domain/classify.py` (`ClassifyConfig` có thêm trường `languages`); `haido_core/steps/aggregate.py` (ghi `stat_language_shares`); `web/lib/city-shares.ts` (thêm `language_share` vào `MeasureKind`). Test riêng của issue này (file do issue này thêm) đổi: `tests/db/test_fr33_stat_city_shares_level.py` (head Alembic mong đợi thành `0012_haido_language_shares`). Test dùng chung mà issue này từng đụng và #115 đổi: `tests/api/test_ad17_routes.py` (thêm `/api/v1/language-shares` vào danh sách route và sửa cách lấy mẫu số theo kiểu số); `tests/api/test_ad17_web_fixtures.py` (thêm test fixture web của `language-shares`); `tests/core/test_ad10_rules_config.py` (`config_version` mong đợi thành `2026-12-07.1`); `tests/db/test_dat20_stat_tables.py` (head Alembic mong đợi thành `0012_haido_language_shares`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `skill_pairs` và cập nhật `_note`); `haido_api/market_source.py` (thêm phương thức `skill_pairs` vào giao diện); `haido_api/routes/market.py` (thêm route `/skill-pairs`); `haido_api/schemas/market.py` (thêm schema `SkillPairsData`); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`); `haido_core/db/snapshot_store.py` (ghi `stat_skill_pairs` trong `replace_stats`); `haido_core/db/tables.py` (thêm bảng `stat_skill_pairs`); `haido_core/steps/aggregate.py` (gọi `aggregate_skill_pairs` và ghi `stat_skill_pairs`) | file test: `tests/api/test_ad17_routes.py` (thêm `/api/v1/skill-pairs` vào danh sách route và mẫu cỡ riêng của `pair_share`); `tests/db/test_dat20_stat_tables.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_fr33_stat_city_shares_level.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117, web): #117 sửa file web mà issue này từng đụng (theo plan, tasks hoặc `git log`): `web/lib/city-shares.ts` (thêm `"pair_share"` vào `MeasureKind` (chỉ thêm)). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117, fixture web): #117 sửa thêm file test mà issue này từng đụng: `tests/api/test_ad17_web_fixtures.py` (thêm bốn ca `skill-pairs` so fixture của web với response của API giả; các ca cũ không đổi). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `level_ladder`); `haido_api/market_source.py` (thêm phương thức `level_ladder` vào giao diện); `haido_api/routes/market.py` (thêm route `/level-ladder`); `haido_api/schemas/market.py` (thêm schema `LevelLadderData` và `RISE_LIMIT`); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`); `tests/api/test_ad17_routes.py` (thêm `/api/v1/level-ladder` vào danh sách route và yêu cầu AD-17); `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `level-ladder`; các ca cũ không đổi). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `haido_core/config.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/steps/aggregate.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
