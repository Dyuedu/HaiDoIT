# Feature Specification: So sánh hai hướng với kỹ năng đã có

**Created**: 2026-12-02
**Status**: Xong (chờ review): #220, #221, #222, #223, #224.
**Input**: GitHub issue [#122](https://github.com/Dyuedu/HaiDoIT/issues/122) — [US-C2] Compare two directions with what I already know; task #220–#224.

## Bối cảnh

Commit `f441f45` (2026-12-02) thêm khung so sánh. Nghiệm thu cùng ngày thấy: số tin lấy theo `cell_id` (ô quay về) thay vì `entry_cell_id`; câu đếm đọc sai nghĩa; không có cache hay tải trước nên đổi vai trò phải tải lại; chưa có kỹ năng thì chỉ có một dòng chữ.

## User Scenarios & Testing

### Kịch bản 1 - Kỹ năng mang sang được (AC1, #220)

1. **Given** hồ sơ có SQL, Git, **When** chọn so sánh với Kỹ sư dữ liệu, **Then** thẻ vai trò đích ghi "2/13 kỹ năng trên lộ trình này bạn đã có" (số `have_on_path`/`path_size` của API) và danh sách "Kỹ năng mang sang được" tô "✓ SQL", "✓ Git".

### Kịch bản 2 - Số tin entry-level của hai vai trò (AC2, #221)

1. **Given** lộ trình Kỹ sư dữ liệu có ô quay về `vn.data_engineer` (22 tin) và ô entry `vn.data_engineer.entry` (4 tin), **Then** thẻ ghi "4 tin entry-level", không ghi 22; thẻ Backend ghi "52 tin entry-level".

### Kịch bản 3 - Đổi vai trò dưới 1 giây (AC1, #222)

1. **Given** đã đối chiếu Kỹ sư dữ liệu, **When** bấm "Chuyển sang hướng Kỹ sư dữ liệu", **Then** lộ trình mới hiện dưới 1 giây, không qua "Đang tải lộ trình…", không gọi lại `/api/v1/learning-path` (bản đã tải khi đối chiếu được dùng lại).

### Kịch bản 4 - Chưa có kỹ năng (AC3, #223)

1. **Given** hồ sơ trống, **Then** khung so sánh mời "Chọn kỹ năng đã có" (link `/ho-so-ky-nang?role=…&level=…`, màn tick kỹ năng của #120) và chọn vai trò đích không hiện phần trùng.

### Kịch bản 5 - Không đánh giá (AC4, #224)

1. **Then** khung so sánh không có "dễ", "khó", "dễ dàng", "khó khăn", "thành công", "cơ hội", hay số phần trăm.

Đợt 2026-12-08 (#326, #211): sửa `web/tests/advisor-compare-share.test.tsx`, `web/tests/cv-gap-triage.test.tsx` — chỉ đổi tên test (thêm mã FR-14 / AD-23 cho #211), thân test không đổi. Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `web/app/components/advisor/cv-advisor-form.tsx`: khi lỗi là `cv_unreadable`, dưới thông báo có lời mời chọn tệp khác và link tới `/ho-so-ky-nang?role=&level=`.
- `web/tests/advisor-cv-roadmap.test.tsx`: thêm test cho lời mời khi CV scan (#196) và dòng tiến trình theo từng khung stream (#203).
- `web/tests/cv-gap-triage.test.tsx`: thêm test câu đồng ý, bảng `cv_gaps` và sao chép thành công (#204); hàm dựng envelope nhận thêm cờ `withGaps`, test cũ không đổi.

Hành vi và AC của issue này không đổi.