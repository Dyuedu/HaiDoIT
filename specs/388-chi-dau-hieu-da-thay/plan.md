# Implementation Plan: Chỉ dấu hiệu đã tìm thấy đứng đầu (#388)

**Spec**: `specs/388-chi-dau-hieu-da-thay/spec.md`

## Summary

`buildWarningView` thêm `missing`, `present` (dòng gộp), `others` (dòng gộp, thay `unrated`); `WarningChecklist` đổi thứ tự (dấu hiệu trước, chi tiết sau) và dùng `<details>`.

## Files

- Code: `web/lib/posting-signals.ts`, `web/app/components/soi-tin/warning-checklist.tsx`.
- Test: `web/tests/gh387-gh388-gh389-soi-tin-result.test.tsx` (mới, khối "#388"), sửa `web/tests/fr31-gh126-warning-checklist.test.tsx` (`unrated` thành `others`).

Không đổi máy chủ, không đổi schema.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/stat_market.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/posting_distributions.py`, `haido_core/steps/aggregate.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
