# Spec: Soi tin — không hồ sơ vẫn xem được so sánh và dấu hiệu (#124 AC4)

**Input**: issue #124 (story US-D1), AC4: "With no saved skills, the person can tick skills or upload a CV first, or see only the market comparison (#125) and the warning check (#126)."
**Status**: Xong 2026-12-08 (AC4). Các AC khác của #124 đã xong trước đó (#230–#239). Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/posting_match.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

## Scenario

### AC4 — không hồ sơ, chọn "Chỉ xem so sánh"
- **Given** người dùng chưa lưu kỹ năng nào và đã dán một tin đọc được
- **When** bấm "Chỉ xem so sánh" ở khung không có hồ sơ
- **Then** màn hiện mục "So với tin tương tự" (#125) kèm câu "Đây là so sánh để bạn tự kiểm, không phải kết luận về tin." và mục "Dấu hiệu cần tự kiểm" (#126) với các dòng "Tự kiểm lại."; không còn mục "đang hoàn thiện".

### AC4 — có hồ sơ
- **Given** người dùng đã lưu kỹ năng
- **When** dán tin
- **Then** hai mục trên hiện ngay dưới phần khớp, không cần bấm gì.

## Ngoài phạm vi
- Ghép tin dán với tin đã thu thập trên nguồn thật (#246, phép 7): nguồn thật luôn `collected = null`, màn nói trung tính.
- Số phân bố của ô trên nguồn `stat` cho `market` (#125): còn `not_ready` tới khi bước tổng hợp ghi phân bố.

- Đợt 2026-12-08 (#387, #388, #389): màn Soi tin thêm khối "Tóm tắt" đầu kết quả (#389, hiện cùng phần so sánh: có hồ sơ thì hiện ngay, không hồ sơ thì sau "Chỉ xem so sánh" — AC4 không đổi), mục "Kỹ năng còn thiếu" có link lộ trình (#387), dấu hiệu đã kích hoạt đứng đầu (#388). `tests/api/test_gh239_soi_tin_ac.py` thêm một test web vào AC7.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
