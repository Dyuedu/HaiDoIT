# Implementation Plan: Hình response của màn người mới và dữ liệu giả

**Branch**: `gh-144-hinh-nguoi-moi` | **Date**: 2026-11-11 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification từ `specs/144-hinh-nguoi-moi/spec.md`

## Summary

Thêm phép thứ ba vào nguồn số liệu thị trường: `newcomer_roles`, route `GET /api/v1/newcomer-roles`. Hình `data` đặt số tin entry-level và n vào hai ô của `meta.cells`, tỷ lệ vào một `Stat` loại mới `level_share` (dưới ngưỡng thì `null_data`). Bản giả đọc mục `newcomer_roles` trong `fake_market.json`. Web có kiểu TypeScript và fixture chép từ API giả.

## Technical Context

**Language/Version**: Python 3.13, FastAPI 0.162, Pydantic 2.14; TypeScript, Next.js 16, Vitest

**Primary Dependencies**: Không thêm gói.

**Storage**: Không đổi cơ sở dữ liệu. Bản giả đọc `haido_api/fixtures/fake_market.json`.

**Testing**: `uv run pytest tests/api tests/domain -q`; `cd web && npx vitest run tests/fr37-newcomer-roles-fixture.test.ts`

**Target Platform**: API trong `haido-prod`; web đọc qua proxy `/api`.

**Constraints**: AD-17 (mọi số là `Stat` hoặc nằm ở `meta`), AD-5 (route không tính), AD-22 (web không tính, không sắp xếp lại).

**Scale/Scope**: 1 route, 10 vai trò giả, 1 loại thước đo mới.

## Constitution Check

- AD-17: số tin entry-level và n là `n` của ô trong `meta.cells`; tỷ lệ là `Stat`; `display` do `suppression_for` quyết; Envelope kiểm `level_share` như các tỷ lệ khác.
- AD-5: route chỉ chuyển cho nguồn.
- Không viết spec vào `_bmad-output/`.

## Project Structure

### Documentation (this feature)

```text
specs/144-hinh-nguoi-moi/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── tasks.md
└── tdd.md
```

### Source Code (repository root)

```text
haido_core/domain/display_policy.py
haido_core/domain/envelope.py
haido_api/schemas/market.py
haido_api/market_source.py
haido_api/fake_market.py
haido_api/stat_market.py
haido_api/routes/market.py
haido_api/fixtures/fake_market.json
docs/api/openapi.json
docs/api/envelope-meta.md
web/lib/city-shares.ts
web/lib/newcomer-roles.ts
web/tests/fixtures/newcomer-roles.json
web/tests/fr37-newcomer-roles-fixture.test.ts
tests/domain/test_ad17_display_policy.py
tests/api/test_fr37_newcomer_roles.py
tests/api/test_ad17_routes.py
tests/api/test_ad17_web_fixtures.py
tests/api/test_dat20_stat_market.py
tests/steps/test_dat20_api_end_to_end.py
```

**Structure Decision**: Số đếm đi qua ô của `meta.cells` thay vì thêm loại `Stat` "count", vì hợp đồng đã đặt mọi cỡ mẫu ở `meta.cells[...].n` và Envelope đã kiểm mọi `cell_id` có mục. Ô entry-level `vn.<role>.entry` cùng quy ước với ô của `skill-rates`. Thêm `level_share` thay vì dùng `composition_share` vì #110 đòi vai trò dưới 30 tin ghi "not enough data", còn `composition_share` dưới ngưỡng thì hiện mờ.

## Complexity Tracking

- `create_app` đòi nguồn cho mọi phép, nên các test của #2 (`test_ad17_routes.py`) và #93 (`test_dat20_stat_market.py`, `test_dat20_api_end_to_end.py`) truyền thêm `newcomer_roles`. Hai issue đó chưa có `specs/`; ghi trong mô tả PR.
- `display_policy.py`, `envelope.py` thuộc #2: thêm một `MeasureKind`, không đổi hành vi của ba loại cũ.

## Thay đổi sau merge (2026-11-11, #163)

#163 (lọc bản đồ theo cấp bậc) sửa các file dùng chung với issue này. Hành vi của `GET /api/v1/newcomer-roles` không đổi.

- `haido_api/fixtures/fake_market.json`: `city_shares` đổi sang dạng `city_shares[role][level]`; thêm ô `<scope>.<role>.entry`. Các ô và mục `newcomer_roles` của #144 giữ nguyên (ghép theo nội dung JSON, không ô nào bị hai bên sửa khác nhau).
- `haido_api/routes/market.py`, `schemas/market.py`, `market_source.py`, `fake_market.py`, `stat_market.py`: `city-shares` nhận tham số tùy chọn `level`, response có `data.level`.
- `docs/api/openapi.json`, `docs/api/envelope-meta.md`: thêm `level` của `city-shares`.
- `tests/api/test_ad17_routes.py`, `test_ad17_web_fixtures.py`, `test_dat20_stat_market.py`, `web/lib/city-shares.ts`: cập nhật cho `level`.

## Thay đổi sau merge (2026-11-12, #212)

#212 (hình response lộ trình học) sửa các file dùng chung với issue này, qua hai đợt (đợt 2 là sửa theo review). Hành vi của issue này không đổi.

- `haido_api/market_source.py`, `fake_market.py`, `stat_market.py`, `routes/market.py`: thêm phép `learning_path` và biến chọn nguồn `HAIDO_MARKET_SOURCE_LEARNING_PATH`; `create_app` đòi nguồn cho phép này (do `SOURCE_ENV` ở `routes/market.py`). `main.py` không đổi.
- `haido_core/domain/envelope.py`: thêm dấu `Ordinal` cho số thứ tự và số đếm của lộ trình (đợt 2 siết: chỉ miễn khi kiểu đúng là `Ordinal` hoặc `Ordinal | None` và giá trị là `int` không âm). `Stat`, `CellMeta`, `Meta` và `MeasureKind.LEVEL_SHARE` của #144 không đổi.
- `haido_api/fixtures/fake_market.json`: mã trong `skill_rates` đổi sang snake_case, thêm và đổi hàng `skill_rates` (đợt 2: `data_engineer/entry` về `vn.data_engineer`, thêm `backend/intern`). Không đụng `cells` hay `newcomer_roles`.
- `docs/api/openapi.json`, `docs/api/envelope-meta.md`: thêm route `learning-path` và ngoại lệ `Ordinal`.
- `tests/api/test_ad17_routes.py`, `test_ad17_web_fixtures.py`, `test_dat20_stat_market.py`, `test_fr33_city_shares_level.py`, `tests/steps/test_dat20_api_end_to_end.py`: thêm nguồn `learning_path` vào các lời gọi `create_app`, thêm route vào `SAMPLE_QUERY` và danh sách yêu cầu của test `display`.

## Ghi chú 2026-11-13 (#148)

`haido_api/stat_market.py` (có `newcomer_roles` thay bản giữ chỗ của #144 từ #146) thêm bảo vệ entry > n. Hình response của #144 không đổi; `docs/api/openapi.json` không đổi. Không AC nào của #144 đổi.

## Ghi chú 2026-11-15 (gộp main vào #212)

Gộp main vào nhánh #212: `haido_api/fixtures/fake_market.json` (`skill_rates`: `pandas`, `spark`, `airflow` trở lại, thêm hai hàng null_data ở `data_engineer/entry`) đổi; `cells`, `city_shares`, `newcomer_roles` không đổi. Không AC nào của issue này đổi.

**Cập nhật 2026-11-27 (#230)**: các file sau của issue này được #230 sửa thêm, hành vi không đổi: `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/market_source.py`, `haido_api/routes/market.py`, `haido_api/stat_market.py`, `tests/api/test_ad17_routes.py`, `tests/api/test_ad17_web_fixtures.py`, `tests/api/test_dat20_stat_market.py`, `tests/steps/test_dat20_api_end_to_end.py`. Xem `specs/230-hinh-soi-tin/plan.md`.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/fake_market.py` (thêm `language_shares` cho bản giả); `haido_api/fixtures/fake_market.json` (thêm khối `language_shares`); `haido_api/market_source.py` (thêm phương thức `language_shares` vào giao diện); `haido_api/routes/market.py` (thêm route `/language-shares`); `haido_api/schemas/market.py` (thêm schema ngoại ngữ); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`); `haido_core/domain/display_policy.py` (thêm kiểu số `language_share`); `haido_core/domain/envelope.py` (thêm khóa `language_scanned` của `n_by_measure`); `web/lib/city-shares.ts` (thêm `language_share` vào `MeasureKind`). Test riêng của issue này (file do issue này thêm) không đổi. Test dùng chung mà issue này từng đụng và #115 đổi: `tests/api/test_ad17_routes.py` (thêm `/api/v1/language-shares` vào danh sách route và sửa cách lấy mẫu số theo kiểu số); `tests/api/test_ad17_web_fixtures.py` (thêm test fixture web của `language-shares`); `tests/domain/test_ad17_display_policy.py` (thêm `LANGUAGE_SHARE` vào bảng trạng thái hiển thị). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `skill_pairs` và cập nhật `_note`); `haido_api/market_source.py` (thêm phương thức `skill_pairs` vào giao diện); `haido_api/routes/market.py` (thêm route `/skill-pairs`); `haido_api/schemas/market.py` (thêm schema `SkillPairsData`); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`); `haido_core/domain/display_policy.py` (thêm loại `pair_share`); `haido_core/domain/envelope.py` (`pair_share` là loại tỷ lệ có mẫu `skill_count`) | file test: `tests/api/test_ad17_routes.py` (thêm `/api/v1/skill-pairs` vào danh sách route và mẫu cỡ riêng của `pair_share`); `tests/domain/test_ad17_display_policy.py` (thêm `pair_share` vào bảng dưới ngưỡng). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117, web): #117 sửa file web mà issue này từng đụng (theo plan, tasks hoặc `git log`): `web/lib/city-shares.ts` (thêm `"pair_share"` vào `MeasureKind` (chỉ thêm)). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117, fixture web): #117 sửa thêm file test mà issue này từng đụng: `tests/api/test_ad17_web_fixtures.py` (thêm bốn ca `skill-pairs` so fixture của web với response của API giả; các ca cũ không đổi). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `level_ladder`); `haido_api/market_source.py` (thêm phương thức `level_ladder` vào giao diện); `haido_api/routes/market.py` (thêm route `/level-ladder`); `haido_api/schemas/market.py` (thêm schema `LevelLadderData` và `RISE_LIMIT`); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`); `tests/api/test_ad17_routes.py` (thêm `/api/v1/level-ladder` vào danh sách route và yêu cầu AD-17); `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `level-ladder`; các ca cũ không đổi). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `haido_core/domain/envelope.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
