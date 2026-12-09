# Red–Green: #326

## Lệnh

- `uv run pytest -q tests/api/test_ad22_market_overview.py tests/api/test_ad17_routes.py`
- `cd web && npx vitest run tests/us-a11-ad22-toan-canh.test.tsx tests/fr338-market-overview-takeaways.test.tsx`

## Hành vi

1. Máy chủ gửi `experience_open` theo ngưỡng 40%, `null` khi dưới ngưỡng mẫu.
2. Máy chủ gửi `city_lead`, `null` khi hai thành phố bằng nhau.
3. Câu nhận định đọc hai trường trên; đổi `meta.cells` không đổi câu.
4. Bốn chỉ số đều có ngày snapshot.
5. Cột `null_data`, vai trò và bên thành phố dưới ngưỡng ghi số tin.

## RED 2026-12-08

- pytest: 4 failed, 10 passed — `AttributeError: 'MarketOverviewData' object has no attribute 'city_lead'` (và `experience_open`).
- vitest: 9 failed, 9 passed — 5 test #338 mới (câu vẫn tự tính, không đọc cờ), AC1 (ba chỉ số không có ngày), AC3 (biểu đồ hai phía bỏ vai trò dưới ngưỡng), 2 test AC5 (cột `null_data` không có ghi chú, dòng "Nhúng" không có ở biểu đồ hai phía).

## GREEN 2026-12-08

- Sinh lại `docs/api/openapi.json` và `web/tests/fixtures/market-overview.json`.
- pytest (hai file trên): 129 passed.
- vitest (hai file trên): 18 passed.
- Toàn bộ suite 2026-12-08 (Postgres 18.6 Docker cho test DB):
  - `uv run ruff check .` sạch.
  - `uv run pytest -q`: 3255 passed, 2 failed — hai ca `tests/api/test_gh239_soi_tin_ac.py` (AC2, AC4) tìm tên test cũ mà #211 đã đổi; sửa bảng phủ AC theo tên mới → 24 passed.
  - `cd web && npx vitest run`: 60 file, 770 passed. `npx tsc --noEmit` sạch; eslint các file sửa sạch.

## Đợt 2026-12-08 (#125)

Lý do: #125 sửa `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Không thêm test cho issue này. RED: không có (không đổi hành vi của issue này). GREEN: `uv run --frozen pytest -q tests` 2881 passed, 541 skipped (test Postgres bỏ qua vì không có DB); `check_gates.py` 10 pass.

- Đợt 2026-12-08 (#387, #388, #389): sửa `docs/api/openapi.json` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/openapi.json`, `haido_api/schemas/market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).
