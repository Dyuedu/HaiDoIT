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
