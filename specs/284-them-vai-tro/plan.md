# Implementation Plan: Thêm bảy vai trò vào danh sách vai trò

**Branch**: `gh-284-them-vai-tro` (tách từ `gh-283-phan-loai-tu-jd`, PR #287 chưa merge) | **Date**: 2026-11-13 | **Spec**: [spec.md](spec.md)

## Summary

Thêm bảy mã vai trò vào `roles` và `[labels.role]` của `config/rules.toml`, làm rỗng `[report_as]` của `config/classify.toml`, thêm bảy chip vào `ROLE_OPTIONS` của web, thêm số giả cho bảy mã vào `haido_api/fixtures/fake_market.json` (city-shares mức `all`, dòng `newcomer_roles`), sinh lại `web/tests/fixtures/newcomer-roles.json`. Bước `aggregate`, API và màn Bản đồ đọc danh sách vai trò từ config nên không đổi code.

## Technical Context

**Language/Version**: Python 3.13; TypeScript 5, Next.js 16, React 19.

**Primary Dependencies**: không thêm gói.

**Storage**: không đổi bảng. Số hàng `stat_*` mỗi snapshot tăng theo số vai trò: 18 vai trò (kể cả `all`) × 9 cấp × 6 mốc số năm × 6 phạm vi = 5832 ô (trước 3564).

**Testing**: `uv run pytest -q` (Postgres), `npm --prefix web run test`, `lint`, `build`.

**Constraints**: `classify_version` không đổi (nhãn đã lưu không đổi, chỉ cách báo cáo đổi). `config_version` đổi. Luật "mỗi mã một nhãn" của `[labels.role]` giữ nguyên.

## Constitution Check

- AD-10: danh sách vai trò và nhãn là config có phiên bản.
- AD-17: vai trò mới đi qua cùng `suppression_for`.
- AD-5: API không đếm; số do `aggregate` ghi.

## Project Structure

```text
config/rules.toml
config/classify.toml
haido_api/fixtures/fake_market.json
web/lib/labels.ts
web/tests/fixtures/newcomer-roles.json
tests/deploy/test_gh284_vai_tro_moi.py                 (mới)
tests/steps/test_gh284_aggregate_vai_tro_moi.py        (mới, Postgres)
web/tests/fr33-role-chips-new-roles.test.tsx           (mới)
tests/core/test_ad10_rules_config.py, tests/core/test_gh283_classify_config.py,
tests/steps/test_gh283_ingest_classify.py, web/tests/fr33-map-screen.test.tsx (sửa theo kỳ vọng mới)
```

## Spec của issue cũ bị đụng

- `config/rules.toml`, `labels.ts`: #163, #280 (bộ lọc dùng chung danh sách vai trò) — thêm đợt TDD.
- `config/classify.toml`, `test_gh283_*`: #283 — thêm đợt TDD, ghi `report_as` đã rỗng.
- `fake_market.json`, `newcomer-roles.json`: #144 — thêm đợt TDD.
- `test_gh162_ban_do_doc_snapshot_that.py`: #162 (không có `specs/`) — ghi tên trong mô tả PR.

## Cập nhật 2026-11-13 theo #293

18 chip vai trò thành một `<select>` (`FilterSelect` trong `map-screen.tsx`, option từ `ROLE_OPTIONS`, giữ thứ tự config, không `optgroup`); `role-chips.tsx` bị xóa. `web/tests/fr33-role-chips-new-roles.test.tsx` (giữ tên file) và `web/tests/fr33-map-screen.test.tsx` đổi theo. `labels.ts` chỉ sửa chú thích. Xem `specs/293-bo-loc-dropdown/`.

## Ghi chú 2026-11-15 (gộp main vào #212)

`tests/steps/test_gh284_aggregate_vai_tro_moi.py`: lời dựng `create_app` thêm `"learning_path": FakeMarket()`. Gộp main vào nhánh #212: `haido_api/fixtures/fake_market.json` (`skill_rates`: `pandas`, `spark`, `airflow` trở lại, thêm hai hàng null_data ở `data_engineer/entry`) đổi; `cells`, `city_shares`, `newcomer_roles` không đổi. Không AC nào của issue này đổi.

**Cập nhật 2026-11-27 (#230)**: các file sau của issue này được #230 sửa thêm, hành vi không đổi: `config/rules.toml`, `haido_api/fixtures/fake_market.json`, `tests/core/test_ad10_rules_config.py`, `tests/steps/test_gh284_aggregate_vai_tro_moi.py`. Xem `specs/230-hinh-soi-tin/plan.md`.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `config/classify.toml` (thêm mục `[languages]`, `classify_version` thành `classify-2026-12-07.1`); `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/fixtures/fake_market.json` (thêm khối `language_shares`). Test riêng của issue này (file do issue này thêm) không đổi. Test dùng chung mà issue này từng đụng và #115 đổi: `tests/core/test_ad10_rules_config.py` (`config_version` mong đợi thành `2026-12-07.1`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fixtures/fake_market.json` (thêm khóa `skill_pairs` và cập nhật `_note`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fixtures/fake_market.json` (thêm khóa `level_ladder`). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/openapi.json`, `haido_api/fixtures/fake_market.json`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
