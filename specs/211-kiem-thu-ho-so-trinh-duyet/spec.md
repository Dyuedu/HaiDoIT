# Kiểm thử hồ sơ trình duyệt

Input: https://github.com/Dyuedu/HaiDoIT/issues/211

Status: Implemented. Đợt 2026-12-08 (#211 mở lại): thêm mã FR-14 / AD-23 vào tên các test còn thiếu (AC2). Đợt 2026-12-08 (#117, web): #117 sửa 1 file web mà issue này từng đụng (chỉ thêm; chi tiết ở plan.md và tdd.md); hành vi và AC của issue này không đổi.

## Scenarios

1. Given hồ sơ hoạt động bình thường, When tìm song ngữ, tick, mở lại hoặc xóa dữ liệu, Then hành vi khớp #120.
2. Given trình duyệt chặn lưu, When tick rồi đổi màn hình, Then cùng phiên nhận mã và cảnh báo; test có mã FR-14 hoặc AD-23.

Đợt 2026-12-08 (#118): #118 sửa 1 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `web/tests/cv-gap-triage.test.tsx`: thêm test câu đồng ý, bảng `cv_gaps` và sao chép thành công (#204); hàm dựng envelope nhận thêm cờ `withGaps`, test cũ không đổi.

Hành vi và AC của issue này không đổi.