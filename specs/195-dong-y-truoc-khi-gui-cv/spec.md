# Xin đồng ý trước khi gửi CV

Input: https://github.com/Dyuedu/HaiDoIT/issues/195

Status: In progress

## Scenarios

1. Given chọn CV nhưng chưa đánh dấu đồng ý, When gửi, Then giao diện không gửi tệp và API từ chối phân tích.
2. Given đọc ô đồng ý, Then thấy thông tin nhà cung cấp, việc không lưu CV và liên kết chính sách.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `web/app/components/advisor/cv-advisor-form.tsx`: khi lỗi là `cv_unreadable`, dưới thông báo có lời mời chọn tệp khác và link tới `/ho-so-ky-nang?role=&level=`.
- `web/tests/advisor-cv-roadmap.test.tsx`: thêm test cho lời mời khi CV scan (#196) và dòng tiến trình theo từng khung stream (#203).

Hành vi và AC của issue này không đổi.