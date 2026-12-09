# Plan: #124 AC4

## File code
- `web/app/components/soi-tin/soi-tin-screen.tsx`: giữ envelope của `posting-check`, truyền `MarketComparison` và `WarningChecklist` vào `MatchResult`.
- `web/app/components/soi-tin/match-result.tsx`: thêm slot `extra`, hiện khi có hồ sơ hoặc đã bấm "Chỉ xem so sánh".
- `web/lib/posting-view.ts`: bỏ hai mục chờ "đang hoàn thiện".
- `haido_api/fake_market.py`, `haido_api/stat_market.py`: `warnings` dựng bằng `posting_warnings.build_warnings` thay cho `not_ready`.

## File test
- Mới: `web/tests/gh124-ac4-so-sanh-dau-hieu.test.tsx`.
- Sửa: `web/tests/gh233-gh236-gh237-soi-tin-screen.test.tsx`, `web/tests/gh237-soi-tin-view.test.ts`, `tests/api/test_gh239_soi_tin_ac.py`, `tests/api/test_ad22_posting_check_query.py`, `tests/api/test_ad17_web_fixtures.py` (hai ca fixture `backend.junior-full`, `backend.junior-full-have`).

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/posting_match.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
