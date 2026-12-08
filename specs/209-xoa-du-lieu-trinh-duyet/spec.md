# Feature Specification: Xóa dữ liệu của trang trong trình duyệt

**Created**: 2026-12-02
**Status**: Xong (chờ review).
**Input**: GitHub issue [#209](https://github.com/Dyuedu/HaiDoIT/issues/209) — Delete the site's data from the browser. Phục vụ #120.

## User Scenarios & Testing

1. **Given** hồ sơ có kỹ năng, **When** bấm "Xóa dữ liệu đã lưu" rồi "Xác nhận xóa", **Then** `localStorage` không còn khóa nào, hồ sơ rỗng, có thông báo đã xóa. (Commit `f57a560`.)
2. **Given** đã trả lời kỹ năng CV thiếu (khóa `haido:cv-gaps`, #200), **When** xóa, **Then** câu trả lời và khung bổ sung CV mất. (Đợt 2026-12-02.)
3. **Given** đang xem link chia sẻ, **When** xóa, **Then** không nhận lại kỹ năng của link. (Đợt 2026-12-02.)

Đợt 2026-12-08 (#326, #211): sửa `web/tests/advisor-compare-share.test.tsx`, `web/tests/cv-gap-triage.test.tsx` — chỉ đổi tên test (thêm mã FR-14 / AD-23 cho #211), thân test không đổi. Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `web/app/components/advisor/cv-advisor-form.tsx`: khi lỗi là `cv_unreadable`, dưới thông báo có lời mời chọn tệp khác và link tới `/ho-so-ky-nang?role=&level=`.
- `web/tests/advisor-cv-roadmap.test.tsx`: thêm test cho lời mời khi CV scan (#196) và dòng tiến trình theo từng khung stream (#203).
- `web/tests/cv-gap-triage.test.tsx`: thêm test câu đồng ý, bảng `cv_gaps` và sao chép thành công (#204); hàm dựng envelope nhận thêm cờ `withGaps`, test cũ không đổi.

Hành vi và AC của issue này không đổi.