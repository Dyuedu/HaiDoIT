# Implementation Plan: Tóm tắt ở đầu kết quả Soi tin (#389)

**Spec**: `specs/389-tom-tat-ket-qua/spec.md`

## Summary

Schema `PostingSummary` + bộ kiểm khớp trong `PostingCheckData`; `posting_summary.py` (`load_summary_thresholds`, `demand_of`, `build_summary`, `attach`); route gắn. Web: kiểu và bộ kiểm trong `posting.ts`, `posting-summary-view.ts` (mới), `result-summary.tsx` (mới), `match-result.tsx` nhận `summary` làm khối đầu, `soi-tin-screen.tsx` nối.

## Files

- Code: `haido_api/posting_summary.py` (mới), `haido_api/schemas/posting.py`, `haido_api/routes/market.py` (posting-check), `config/rules.toml` (bảng mới `[posting_summary]`), `web/lib/posting.ts`, `web/lib/posting-summary-view.ts` (mới), `web/app/components/soi-tin/result-summary.tsx` (mới), `web/app/components/soi-tin/match-result.tsx`, `web/app/components/soi-tin/soi-tin-screen.tsx`.
- Test: `tests/api/test_gh387_gh389_posting_summary.py` (mới), `web/tests/gh387-gh388-gh389-soi-tin-result.test.tsx` (mới); sửa `tests/api/posting_examples.py` (dựng lại tóm tắt sau khi thay `market`/`warnings`), `tests/api/test_fr30_fr31_posting_ready_shapes.py` (4 test đổi hình hợp lệ bỏ tóm tắt), `tests/api/test_ad22_posting_check_query.py` (bỏ `summary` khi so), `tests/api/test_fr28_posting_check.py` (tập khóa), `tests/api/test_ad17_ordinal_allowlist.py` (ba trường `Ordinal`), `tests/api/test_gh239_soi_tin_ac.py` (thêm test vào AC7 của #124).
- Tài liệu: `docs/api/envelope-meta.md` (mô tả `next_steps`, `summary`), `docs/api/openapi.json` (sinh lại), `web/tests/fixtures/posting-check-*.json` (sinh lại).

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/stat_market.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/posting_distributions.py`, `haido_core/steps/aggregate.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
