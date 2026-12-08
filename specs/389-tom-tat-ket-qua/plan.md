# Implementation Plan: Tóm tắt ở đầu kết quả Soi tin (#389)

**Spec**: `specs/389-tom-tat-ket-qua/spec.md`

## Summary

Schema `PostingSummary` + bộ kiểm khớp trong `PostingCheckData`; `posting_summary.py` (`load_summary_thresholds`, `demand_of`, `build_summary`, `attach`); route gắn. Web: kiểu và bộ kiểm trong `posting.ts`, `posting-summary-view.ts` (mới), `result-summary.tsx` (mới), `match-result.tsx` nhận `summary` làm khối đầu, `soi-tin-screen.tsx` nối.

## Files

- Code: `haido_api/posting_summary.py` (mới), `haido_api/schemas/posting.py`, `haido_api/routes/market.py` (posting-check), `config/rules.toml` (bảng mới `[posting_summary]`), `web/lib/posting.ts`, `web/lib/posting-summary-view.ts` (mới), `web/app/components/soi-tin/result-summary.tsx` (mới), `web/app/components/soi-tin/match-result.tsx`, `web/app/components/soi-tin/soi-tin-screen.tsx`.
- Test: `tests/api/test_gh387_gh389_posting_summary.py` (mới), `web/tests/gh387-gh388-gh389-soi-tin-result.test.tsx` (mới); sửa `tests/api/posting_examples.py` (dựng lại tóm tắt sau khi thay `market`/`warnings`), `tests/api/test_fr30_fr31_posting_ready_shapes.py` (4 test đổi hình hợp lệ bỏ tóm tắt), `tests/api/test_ad22_posting_check_query.py` (bỏ `summary` khi so), `tests/api/test_fr28_posting_check.py` (tập khóa), `tests/api/test_ad17_ordinal_allowlist.py` (ba trường `Ordinal`), `tests/api/test_gh239_soi_tin_ac.py` (thêm test vào AC7 của #124).
- Tài liệu: `docs/api/envelope-meta.md` (mô tả `next_steps`, `summary`), `docs/api/openapi.json` (sinh lại), `web/tests/fixtures/posting-check-*.json` (sinh lại).
