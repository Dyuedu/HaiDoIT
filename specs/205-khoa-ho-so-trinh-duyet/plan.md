# Implementation Plan: Khóa hồ sơ trình duyệt và danh sách kỹ năng mồi

**Branch**: `gh-205-khoa-ho-so` | **Date**: 2026-11-11 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification từ `specs/205-khoa-ho-so-trinh-duyet/spec.md`

## Summary

Chốt hợp đồng biên trình duyệt (AD-23) thành code: module `web/lib/haido-keys.ts` có danh sách khóa đóng, đọc/ghi hồ sơ đã chuẩn hóa, và xóa theo tiền tố. Chốt định dạng mã kỹ năng ở cả Python và TypeScript. Thêm danh sách kỹ năng mồi ở `haido_core/vocab/skills_seed.json` và route `GET /api/v1/skills` để web đọc qua proxy `/api`.

## Technical Context

**Language/Version**: Python 3.13, FastAPI 0.162, Pydantic 2.14; TypeScript, Next.js 16, Vitest

**Primary Dependencies**: Không thêm gói.

**Storage**: `localStorage` của trình duyệt. Không đổi cơ sở dữ liệu.

**Testing**: `uv run pytest tests/core/test_fr13_skill_seed.py tests/api`; `cd web && npx vitest run tests/ad23-haido-keys.test.ts`

**Target Platform**: Web trên máy tính và điện thoại; API trong project `haido-prod`.

**Constraints**: Chỉ `haido-keys.ts` được chạm `localStorage` (cổng AD-23). Web không cộng, chia hay đếm trên mã kỹ năng (AD-22). Image web chỉ chép `web/`, nên danh sách mồi đi qua API.

**Scale/Scope**: 3 khóa, 100 kỹ năng mồi, 1 route đọc.

## Constitution Check

- AD-23: khóa có tiền tố `haido:`, khai trong một module, xóa theo tiền tố, mã phiên nằm trong danh sách.
- AD-22: module chỉ lưu và lọc mã, không tính toán.
- AD-17: route không có số nên không dùng Envelope; test AD-17 khai ngoại lệ tường minh và kiểm không có số.
- Không viết spec vào `_bmad-output/`.

## Project Structure

### Documentation (this feature)

```text
specs/205-khoa-ho-so-trinh-duyet/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── tasks.md
└── tdd.md
```

### Source Code (repository root)

```text
haido_core/vocab/skills.py
haido_core/vocab/skills_seed.json
haido_api/routes/skills.py
haido_api/schemas/skills.py
haido_api/main.py
docs/api/openapi.json
web/lib/haido-keys.ts
tests/core/test_fr13_skill_seed.py
tests/api/test_fr13_skills_route.py
tests/api/test_ad17_routes.py
web/tests/ad23-haido-keys.test.ts
```

**Structure Decision**: Một khóa hồ sơ thay cho mỗi trường một khóa, để vai trò, cấp bậc và kỹ năng không lệch nhau và có trường `v` để chuyển đổi về sau. Danh sách mồi có một nguồn duy nhất trong `haido_core`, web đọc qua API, để #96 thay file mà không đụng web.

## Complexity Tracking

`tests/api/test_ad17_routes.py` là test của #2 (chưa có `specs/`). Nó thêm `NUMBERLESS_ROUTES` để route không có số không bị bắt dùng Envelope, nhưng vẫn bị kiểm là không có số.

Cập nhật 2026-11-11 (#163): `docs/api/openapi.json` được sinh lại vì `GET /api/v1/city-shares` có thêm tham số `level` và `data.level`; `tests/api/test_ad17_routes.py` sửa stub nguồn và danh sách yêu cầu của fixture theo cấp bậc. Route `/api/v1/skills` và mọi AC của #205 không đổi.

## Thay đổi sau merge (2026-11-12, #212)

#212 (hình response lộ trình học) sửa các file dùng chung với issue này, qua hai đợt (đợt 2 là sửa theo review). Hành vi của issue này không đổi.

- `haido_api/market_source.py`, `fake_market.py`, `stat_market.py`, `routes/market.py`: thêm phép `learning_path` và biến chọn nguồn `HAIDO_MARKET_SOURCE_LEARNING_PATH`; `create_app` đòi nguồn cho phép này (do `SOURCE_ENV` ở `routes/market.py`). `main.py` không đổi.
- `haido_api/fixtures/fake_market.json`: mã trong `skill_rates` đổi sang snake_case, thêm và đổi hàng `skill_rates` (đợt 2: `data_engineer/entry` về `vn.data_engineer`, thêm `backend/intern`). Không đụng `cells` hay `newcomer_roles`.
- `docs/api/openapi.json`, `docs/api/envelope-meta.md`: thêm route `learning-path` và ngoại lệ `Ordinal`.
- `tests/api/test_ad17_routes.py`, `test_ad17_web_fixtures.py`, `test_dat20_stat_market.py`, `test_fr33_city_shares_level.py`, `tests/steps/test_dat20_api_end_to_end.py`: thêm nguồn `learning_path` vào các lời gọi `create_app`, thêm route vào `SAMPLE_QUERY` và danh sách yêu cầu của test `display`.

## Ghi chú 2026-11-15 (gộp main vào #212)

Gộp main vào nhánh #212: `haido_api/fixtures/fake_market.json` (`skill_rates`: `pandas`, `spark`, `airflow` trở lại, thêm hai hàng null_data ở `data_engineer/entry`) đổi; `cells`, `city_shares`, `newcomer_roles` không đổi. Không AC nào của issue này đổi.

**Cập nhật 2026-11-27 (#230)**: các file sau của issue này được #230 sửa thêm, hành vi không đổi: `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/main.py`, `haido_api/market_source.py`, `tests/api/test_ad17_routes.py`, `tests/steps/test_dat20_api_end_to_end.py`. Xem `specs/230-hinh-soi-tin/plan.md`.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/fake_market.py` (thêm `language_shares` cho bản giả); `haido_api/fixtures/fake_market.json` (thêm khối `language_shares`); `haido_api/market_source.py` (thêm phương thức `language_shares` vào giao diện). Test riêng của issue này (file do issue này thêm) không đổi. Test dùng chung mà issue này từng đụng và #115 đổi: `tests/api/test_ad17_routes.py` (thêm `/api/v1/language-shares` vào danh sách route và sửa cách lấy mẫu số theo kiểu số). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `skill_pairs` và cập nhật `_note`); `haido_api/market_source.py` (thêm phương thức `skill_pairs` vào giao diện) | file test: `tests/api/test_ad17_routes.py` (thêm `/api/v1/skill-pairs` vào danh sách route và mẫu cỡ riêng của `pair_share`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117, fixture web): #117 sửa thêm file test mà issue này từng đụng: `tests/api/test_ad17_web_fixtures.py` (thêm bốn ca `skill-pairs` so fixture của web với response của API giả; các ca cũ không đổi). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `level_ladder`); `haido_api/market_source.py` (thêm phương thức `level_ladder` vào giao diện); `tests/api/test_ad17_routes.py` (thêm `/api/v1/level-ladder` vào danh sách route và yêu cầu AD-17); `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `level-ladder`; các ca cũ không đổi). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
