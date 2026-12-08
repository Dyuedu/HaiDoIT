# Tasks: Tóm tắt ở đầu kết quả Soi tin (#389)

Task test đứng trước task code.

- [x] T1 Viết test máy chủ `test_ad22_gh389_*`, `test_ad10_gh389_*` (20 test kể cả tham số hóa). Chạy, ghi RED.
- [x] T2 Viết test web "#389 ..." (6 test). Chạy, ghi RED.
- [x] T3 Schema `PostingSummary` và bộ kiểm khớp; `posting_summary.py`; `[posting_summary]` trong `rules.toml`; gắn ở route.
- [x] T4 Sửa test cũ chịu ảnh hưởng (ví dụ `ready`, tập khóa, danh sách `Ordinal`); sinh lại `openapi.json` và fixture.
- [x] T5 Web: `posting.ts`, `posting-summary-view.ts`, `result-summary.tsx`, nối vào `match-result.tsx` và màn.
- [x] T6 Chạy lại, ghi GREEN; ruff, tsc, eslint, cổng kiểm.
