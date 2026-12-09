# Feature Specification: Màn "Soi tin" (dán tin, vai trò và cấp, kết quả khớp)

**Feature Branch**: `gh-237-man-soi-tin`

**Created**: 2026-12-06

**Status**: Implemented, chờ merge. Lát 2 của story #124: màn web trên hợp đồng hai bước đã chốt ở #230. Phần #234, #235 (đánh dấu có/thiếu, danh sách đầu CV) đã có ở API; #125 (so thị trường) và #126 (dấu hiệu cần kiểm) còn `not_ready` nên màn chỉ hiện hai mục "đang hoàn thiện".

**Input**: GitHub issues [#233](https://github.com/Dyuedu/HaiDoIT/issues/233) (hiện vai trò và cấp, đổi được), [#236](https://github.com/Dyuedu/HaiDoIT/issues/236) (từ chối chữ không phải tin tuyển dụng), [#237](https://github.com/Dyuedu/HaiDoIT/issues/237) (hiện kết quả và nói chữ dán không được lưu). Cùng phục vụ story #124 (US-D1).

## Quyết định thiết kế

- Một cột, dùng được ở 360 px: form dán, rồi kết quả. Dùng lại client của #230 (`web/lib/posting.ts`: `fetchPostingRead`, `fetchPostingCheck`); API và schema không đổi.
- Mọi ánh xạ nằm ở hàm thuần `web/lib/posting-view.ts`. Web không tính số nào (AD-22): phần trăm mức khớp, số có/tổng của nhóm, tỷ lệ nhắc và số tin của ô là giá trị của API, chỉ định dạng bằng `formatPercent` và `formatCount`.
- Chữ dán chỉ ở state của màn, không vào `localStorage`, không vào URL của bước hai (AD-11, AD-23). Trần 20.000 ký tự lấy từ hợp đồng (`MAX_TEXT_CHARS` của `haido_api/schemas/posting.py`, `maxLength` của OpenAPI).
- Đổi vai trò hoặc cấp chỉ gọi lại `fetchPostingCheck` với kết quả đọc đã giữ; không đọc lại, không dán lại.
- Hồ sơ lấy từ `profile-store` (`useSyncExternalStore`). Không có hồ sơ thì khung "Chưa có kỹ năng nào của bạn để so" chặn hai mục so sánh cho tới khi bấm "Chỉ xem so sánh".

## Kịch bản (mỗi AC của #233, #236, #237 một hoặc nhiều)

### #233

1. **Given** tin hợp lệ đã đọc, **When** kết quả hiện, **Then** ô Vai trò và ô Cấp bậc ở đầu kết quả, điền sẵn từ bước một; nếu `meta` có `fallback_label` thì hiện câu "Số liệu lấy từ: ...". (AC "role and level visible")
2. **Given** kết quả đang hiện, **When** đổi cấp bậc (hoặc vai trò), **Then** đúng một lần gọi `posting-check` nữa và không gọi `posting-reads`. (AC "recalculates without a second paste")

### #236

3. **Given** bước một trả `is_posting = false` với lý do `not_posting`, `too_short` hoặc `not_it`, **When** màn nhận, **Then** hiện "Không tìm thấy tin tuyển dụng" và một câu riêng cho từng lý do. (AC "says it could not find a posting")
4. **Given** như trên, **Then** không gọi `posting-check`, không có kỹ năng nào được đánh dấu "Có" hoặc "Thiếu", không có vùng kết quả. (AC "no skill marked")
5. **Given** đã có kết quả, **When** dán tin khác và bấm Soi tin, **Then** kết quả cũ bị thay (không còn hiện).

### #237

6. **Given** màn vừa mở, **Then** có dòng "Nội dung bạn dán không được lưu.", bộ đếm "0 / 20.000 ký tự", nhãn "Dán nội dung tin tuyển dụng" và nút "Soi tin" (khóa khi ô trống). (AC "says not stored")
7. **Given** kết quả bất kỳ, **Then** không chữ nào trên màn là câu khuyên nộp hay không nộp ("nên nộp", "đừng nộp", "hãy nộp", "không nên nộp"); chân trang chỉ nói đây là so sánh với thị trường. (AC "no line tells to apply")
8. **Given** có hồ sơ kỹ năng, **Then** hiện mức khớp (phần trăm của API), đếm có/tổng theo nhóm Cốt lõi, Phổ biến, Riêng công ty, từng kỹ năng "✓ Có" hoặc "✗ Thiếu" kèm "% tin nhắc", mục "Nên đưa lên đầu CV", hai mục "So với thị trường" và "Dấu hiệu cần kiểm" ghi "đang hoàn thiện" (không số giả), và chân trang có số tin của ô, ngày snapshot, nguồn.
9. **Given** không có hồ sơ, **Then** vẫn hiện nhóm và tỷ lệ nhưng không có mức khớp, không dấu Có/Thiếu, không đếm có/tổng; khung có ba lối: "Đánh dấu kỹ năng" (`/ho-so-ky-nang`), "Tải CV" (`/co-van`), "Chỉ xem so sánh". (AC "no saved skills")
10. **Given** khung đó, **When** bấm "Chỉ xem so sánh", **Then** khung biến mất và hiện hai mục so sánh "đang hoàn thiện".
11. **Given** `match.status = not_enough_data`, **Then** nói chưa đủ tin để chia nhóm, vẫn liệt kê kỹ năng không chia nhóm. **Given** `no_skills`, **Then** nói tin không nêu kỹ năng nào đã biết.

### Giới hạn, lỗi, trạng thái

12. **Given** chữ dài hơn 20.000 ký tự, **Then** nút khóa, câu nêu giới hạn 20.000 ký tự hiện, không gọi API. 413 `text_too_long` từ máy chủ cũng nêu giới hạn và không có "Thử lại". (#124 "refused before it is read")
13. **Given** đang đọc, **Then** "Đang đọc tin…" trong vùng `aria-live` và nút khóa.
14. **Given** 503 `read_unavailable` hoặc `check_unavailable`, **Then** câu lỗi tạm thời và nút "Thử lại" (đọc lại hoặc chỉ gọi lại bước hai). 429 `rate_limited`: dặn đợi, có "Thử lại". 404 `unknown_cell`: chưa có số cho vai trò và cấp này, thanh vai trò và cấp vẫn đổi được. `unreadable` hoặc lỗi mạng: lỗi chung có "Thử lại".

## Yêu cầu phi chức năng

- Chạm tối thiểu 44 px (`min-h-target`), vòng focus chung `:focus-visible`, nhãn cho mọi ô nhập, `aria-live` cho trạng thái, danh sách là `<ul>`/`<li>` thật. Không có biểu đồ nên không cần bảng thay thế.
- Cổng "Banned wording" (FR-25/31/47) sạch; số trong chữ chỉ là giá trị đã định dạng của API.

Đợt 2026-12-08 (#326, #211): sửa `web/tests/gh233-gh236-gh237-soi-tin-screen.test.tsx` — chỉ đổi tên test (thêm mã FR-14 / AD-23 cho #211), thân test không đổi. Hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#124 AC4): ghép vào màn Soi tin; `warnings` của `posting-check` dựng bằng `posting_warnings.build_warnings` ở cả nguồn giả và `stat`; mục chờ "đang hoàn thiện" bỏ khỏi `posting-view.ts`. Xem `specs/124-soi-tin-chi-xem-so-sanh/`.

- Đợt 2026-12-08 (#387, #388, #389): `posting-view.ts` thêm `nextSteps` và `learningPathHref` (#387); `match-result.tsx` nhận khối tóm tắt làm khối đầu (#389) và vẽ mục "Kỹ năng còn thiếu"; các test màn cũ không đổi tên và vẫn xanh.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
