# Feature Specification: Toàn cảnh thị trường IT (sửa sau khi mở lại)

**Feature Branch**: `feat/final-1112`

**Created**: 2026-12-08

**Status**: Implemented, chờ merge. AC6 phần điện thoại 360 px, bàn phím và trình đọc màn hình còn chờ kiểm tay. Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/openapi.json`, `haido_api/schemas/market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#326](https://github.com/Dyuedu/HaiDoIT/issues/326) — See the shape of the IT job market at a glance. Mở lại ngày 2026-12-08 vì AC7 (AD-22) không đạt, AC1 và AC5 đạt một phần.

## Bối cảnh

Bốn task con (#327–#330) đã xong. Kiểm lại ngày 2026-12-08 thấy:

- Câu nhận định của #338 tự chia trên trình duyệt (`(0 năm + không ghi) / tổng ≥ 40%`) và tự so tỷ trọng Hà Nội với TP.HCM để chọn vai trò. Trái AD-22.
- Chỉ chỉ số đầu ghi ngày snapshot.
- Biểu đồ hai phía bỏ vai trò dưới ngưỡng; bên dưới ngưỡng chỉ mờ, không ghi số tin. Cột ẩn số (`null_data`) không ghi số tin.

## User Scenarios & Testing

### User Story 1 - Toàn cảnh đúng AD-22 (Priority: P1)

Sinh viên mở Insights, đọc bốn chỉ số, các biểu đồ và câu nhận định. Mọi số và mọi phép so đều do máy chủ làm.

**Acceptance Scenarios**:

1. **Given** envelope của bản giả, **When** mở Insights, **Then** cả bốn chỉ số đều có số tin và ngày snapshot. (AC1)
2. **Given** pie, cột, hai phía, **When** mở Insights, **Then** hành vi như #329 (không đổi). (AC2, AC3)
3. **Given** câu nhận định, **When** dựng view, **Then** không có chữ số. (AC4)
4. **Given** một nhóm dưới ngưỡng ở cột (kể cả `null_data`), ở vai trò của biểu đồ hai phía, hay ở một bên thành phố, **When** dựng view, **Then** nhóm đó mờ đi và ghi "Mới có N tin, chưa đủ 30" (hoặc "Chưa có tin nào"). Vai trò dưới ngưỡng vẫn có dòng ở biểu đồ hai phía. (AC5)
5. **Given** mỗi biểu đồ, **When** mở "Xem bảng số", **Then** bảng có cùng số, kể cả ghi chú số tin của nhóm dưới ngưỡng. (AC6, phần bảng)
6. **Given** máy chủ gửi `experience_open` và `city_lead`, **When** dựng câu nhận định, **Then** câu đọc theo hai trường đó; đổi số tin các mốc năm trong `meta.cells` không đổi câu; trường `null` thì bỏ câu tương ứng. (AC7)

### Edge Cases

- Cả nhóm dưới ngưỡng mẫu: `experience_open = null`, không có câu về kinh nghiệm.
- Hà Nội và TP.HCM bằng nhau hoặc một bên ẩn số: `city_lead = null`, không có câu về hai thành phố.

## Requirements

- **FR-001**: `MarketOverviewData` có `experience_open: bool | null` (ngưỡng `EXPERIENCE_OPEN_SHARE = 0.4` ở máy chủ) và `city_lead: {more, less, roles_leaning_more, roles_leaning_less} | null` (tối đa ba vai trò mỗi bên, chỉ vai trò có tỷ trọng `shown`, trừ `other`, theo thứ tự `roles`).
- **FR-002**: Web không chia, không so tỷ trọng để chọn câu; chỉ đọc hai trường trên.
- **FR-003**: Không thêm lời gọi API mới (giữ AC "no new API call" của #338).

## Ngoài phạm vi

- Kiểm tay trên điện thoại 360 px, bàn phím và trình đọc màn hình (AC6) — việc của người.

**Đợt 2026-12-08 (#125):** #125 sửa `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#387, #388, #389): sửa `docs/api/openapi.json` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
