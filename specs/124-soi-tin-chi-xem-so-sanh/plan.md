# Plan: #124 AC4

## File code
- `web/app/components/soi-tin/soi-tin-screen.tsx`: giữ envelope của `posting-check`, truyền `MarketComparison` và `WarningChecklist` vào `MatchResult`.
- `web/app/components/soi-tin/match-result.tsx`: thêm slot `extra`, hiện khi có hồ sơ hoặc đã bấm "Chỉ xem so sánh".
- `web/lib/posting-view.ts`: bỏ hai mục chờ "đang hoàn thiện".
- `haido_api/fake_market.py`, `haido_api/stat_market.py`: `warnings` dựng bằng `posting_warnings.build_warnings` thay cho `not_ready`.

## File test
- Mới: `web/tests/gh124-ac4-so-sanh-dau-hieu.test.tsx`.
- Sửa: `web/tests/gh233-gh236-gh237-soi-tin-screen.test.tsx`, `web/tests/gh237-soi-tin-view.test.ts`, `tests/api/test_gh239_soi_tin_ac.py`, `tests/api/test_ad22_posting_check_query.py`, `tests/api/test_ad17_web_fixtures.py` (hai ca fixture `backend.junior-full`, `backend.junior-full-have`).
