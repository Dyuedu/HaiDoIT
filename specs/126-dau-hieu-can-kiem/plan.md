# Plan: Dấu hiệu cần kiểm (#126; #244–#247)

Theo `docs/templates/spec-driven-sdd/plan-template.md`, bỏ phần riêng của Spec Kit.

## Tóm tắt

Máy chủ dựng `warnings` `ready` (hình đã chốt ở #230) bằng một hàm thuần; web có một hàm thuần đặt câu và một component vẽ. Không đổi schema, không đổi OpenAPI.

## File code

- `haido_api/posting_warnings.py` (mới): `SignThresholds`, `MarketSignInputs`, `facts_of_read`, `build_checklist`, `build_signs`, `build_warnings`.
- `web/lib/posting-signals.ts` (mới): `buildWarningView`, các câu cố định (`NO_MATCH_TEXT`, `MATCH_TEXT`, `CHECK_YOURSELF`, `SIGNS_DISCLAIMER`, `SALARY_NOTE_TEXT`, `NO_SIGNS_TEXT`). Danh sách cụm cấm chỉ nằm trong test: cổng FR-25/31/47 quét mã sản phẩm, nên không được có chuỗi đó ở `web/lib`.
- `web/app/components/soi-tin/warning-checklist.tsx` (mới): `WarningChecklist({check, read})`.

## File test

- `tests/api/test_fr31_gh126_posting_warnings.py` (mới).
- `web/tests/fr31-gh126-warning-checklist.test.tsx` (mới).

## Không đụng

`haido_api/schemas/posting.py`, `web/lib/posting.ts` (dùng lại kiểu và hằng), `posting_match.py`, `fake_market.py`, `stat_market.py`, `soi-tin-screen.tsx`, `match-result.tsx`, `haido_api/posting_read.py` (đủ trường, không cần thêm).

## Cách nối (cho người nối)

Máy chủ, trong `posting_check` của `FakeMarket` và `StatMarket`, thay `PostingWarnings(status="not_ready", ...)` bằng
`build_warnings(facts, level=level, match=match, level_groups=<rules>.level_groups, market=MarketSignInputs(...))`. `market` để `None` tới khi #125 có P90/P75 số kỹ năng, P25 lương và lương trần quy VND tháng.

Web, trong `soi-tin-screen.tsx`: `<WarningChecklist check={envelope.data} read={read} />` thay cho mục "đang hoàn thiện" của `warnings`.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/posting_match.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi thay đổi nhưng quy tắc và AC không đổi: số P25 lương của ô cho D3 nay có khi ô có từ 30 cụm ghi lương (lương đã giải ở `ingest`, #191), nên D3 ở nguồn `stat` có thể đánh giá được thay vì luôn `not_enough_data` vì thiếu lương. Test: `tests/steps/test_gh191_market_salary_end_to_end.py`. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): `haido_api/posting_market_signs.py` (`market_sign_inputs(upto_factor=)`: `salary_ceiling_vnd_month` là mức cao nhất tin ghi, `salary_compared_vnd_month` qua `posting_match.posting_salary_value`), `haido_api/stat_market.py`, `haido_api/fake_market.py` (truyền hệ số của luật đã tiêm). Vòng sửa review cùng ngày: `haido_api/posting_warnings.py` (`MarketSignInputs.salary_compared_vnd_month`, `sign_d3` bắn theo giá trị so, lương 0 là `no_numeric_salary`), `haido_api/schemas/posting.py` (`HighReqLowPayFact.compared_vnd_month`), `web/lib/posting.ts` (kiểu và kiểm), `web/lib/posting-signals.ts` (hai dòng "Lương cao nhất tin ghi" và "Mức lương dùng để so"), `docs/api/envelope-meta.md`, `docs/api/openapi.json`. Test: `tests/api/test_gh191_soi_tin_pay.py` (D3), `tests/api/test_fr31_gh126_posting_warnings.py`, `tests/api/test_gh125_market_signs.py`, `tests/api/test_fr30_fr31_posting_ready_shapes.py`, `tests/api/test_ad17_ordinal_allowlist.py`, `tests/api/posting_examples.py`.
