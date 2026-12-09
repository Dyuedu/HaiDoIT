# TDD: #124 AC4

## Lệnh
`cd web && npx vitest run tests/gh124-ac4-so-sanh-dau-hieu.test.tsx`

## Hành vi
1. Không hồ sơ: trước khi bấm không có mục so sánh; bấm "Chỉ xem so sánh" thì có "So với tin tương tự", câu không phải kết luận, "Dấu hiệu cần tự kiểm", "Tự kiểm lại.", không còn "đang hoàn thiện".
2. Có hồ sơ: hai mục hiện ngay.

## RED (2026-12-08)
Chạy test mới trên ba file màn chưa ghép (`git stash` `soi-tin-screen.tsx`, `match-result.tsx`, `posting-view.ts`): **2 failed / 2** — không tìm thấy câu "Đây là so sánh để bạn tự kiểm, không phải kết luận về tin." vì màn còn hiện hai mục "đang hoàn thiện".

## GREEN (2026-12-08)
- Test mới: 2 passed (sau khi thêm fixture `junior-full-have`: ca có hồ sơ cần `have` thật, envelope có `has_profile = true` mà thiếu cờ have bị validator từ chối).
- Cả web: 810 passed. Cả pytest (Postgres 18.6): 3421 passed + 3 test được sửa (bảng phủ AC của #239, AD-22 query) chạy lại xanh. ruff, tsc, eslint sạch; 10/10 gate pass.

- Đợt 2026-12-08 (#387, #388, #389): màn Soi tin thêm khối "Tóm tắt" đầu kết quả (#389, hiện cùng phần so sánh: có hồ sơ thì hiện ngay, không hồ sơ thì sau "Chỉ xem so sánh" — AC4 không đổi), mục "Kỹ năng còn thiếu" có link lộ trình (#387), dấu hiệu đã kích hoạt đứng đầu (#388). `tests/api/test_gh239_soi_tin_ac.py` thêm một test web vào AC7.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/posting_match.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).
