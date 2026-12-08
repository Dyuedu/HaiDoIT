# Spec: Soi tin — không hồ sơ vẫn xem được so sánh và dấu hiệu (#124 AC4)

**Input**: issue #124 (story US-D1), AC4: "With no saved skills, the person can tick skills or upload a CV first, or see only the market comparison (#125) and the warning check (#126)."
**Status**: Xong 2026-12-08 (AC4). Các AC khác của #124 đã xong trước đó (#230–#239).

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
