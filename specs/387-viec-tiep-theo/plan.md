# Implementation Plan: Kỹ năng còn thiếu thành việc tiếp theo (#387)

**Spec**: `specs/387-viec-tiep-theo/spec.md`

## Summary

Thêm `next_steps` vào `PostingCheckData` (mặc định `null` để hai nguồn không phải đổi), tính trong `haido_api/posting_summary.py`, gắn ở route `posting-check`. Web: `buildCheckView` thêm `nextSteps` (tên, nhóm, tỷ lệ, href), `MatchResult` vẽ mục "Kỹ năng còn thiếu".

## Technical Context

Python 3.12, FastAPI, Pydantic v2; Next.js, React, vitest. Không đổi cơ sở dữ liệu.

## Constitution Check

AD-22 (thứ tự ở máy chủ), AD-11 (không có chữ của tin), DEC-6 (câu không có chữ số), AD-17 (không số trần mới).

## Files

- Code: `haido_api/posting_summary.py` (mới), `haido_api/schemas/posting.py`, `haido_api/routes/market.py` (phần posting-check), `web/lib/posting.ts`, `web/lib/posting-view.ts`, `web/app/components/soi-tin/match-result.tsx`.
- Test: `tests/api/test_gh387_gh389_posting_summary.py` (mới), `web/tests/gh387-gh388-gh389-soi-tin-result.test.tsx` (mới), sửa `tests/api/test_fr28_posting_check.py` (tập khóa của `data`).
- Sinh lại: `docs/api/openapi.json`, `web/tests/fixtures/posting-check-*.json`; ghi chú ở `docs/api/envelope-meta.md`.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/stat_market.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/posting_distributions.py`, `haido_core/steps/aggregate.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
