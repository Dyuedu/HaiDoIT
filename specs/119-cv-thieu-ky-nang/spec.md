# Feature Specification: Biết vì sao CV chưa được gọi — trả lời từng kỹ năng thiếu, danh sách bổ sung CV

**Created**: 2026-12-02
**Status**: Task #200, #201, #202 xong (chờ review). Story #119 còn mở: #194–#199, #203, #204 chưa thuộc đợt này.
**Input**: GitHub issue [#119](https://github.com/Dyuedu/HaiDoIT/issues/119) — [US-B1] Find out why my CV isn't getting callbacks; task #200, #201, #202.

## Bối cảnh

Commit `bb066b0` (2026-12-02) thêm phần trả lời kỹ năng thiếu nhưng nghiệm thu cùng ngày thấy: chỉ 8 kỹ năng đầu được trả lời; khi chưa chọn, nút "Chưa biết" đã sáng sẵn; câu trả lời chỉ nằm trong state nên mất khi tải lại; danh sách bổ sung CV chỉ sao chép được, không tải kèm lộ trình được.

## User Scenarios & Testing

### Kịch bản 1 - Trả lời từng kỹ năng thiếu (AC3 của #119, #200)

1. **Given** kết quả CV có 10 kỹ năng thiếu (7 cốt lõi, 3 thường gặp), **When** xem phần "Xác nhận kỹ năng chưa thấy trong CV", **Then** cả 10 có ba nút "Đã biết, CV chưa ghi", "Chưa biết", "Không liên quan", và chưa nút nào được chọn.
2. **Given** đã chọn "Không liên quan" cho Docker, **When** mở lại trang rồi tải CV lần nữa, **Then** Docker vẫn ở "Không liên quan".
3. **Given** Java đang "Đã biết", **When** đổi sang "Chưa biết", **Then** Java rời danh sách bổ sung CV và rời hồ sơ kỹ năng.

### Kịch bản 2 - Danh sách bổ sung CV (AC4 của #119, #201)

1. **Given** Java được chọn "Đã biết, CV chưa ghi", **Then** khung "Nên bổ sung ngay vào CV" có Java, sao chép được.
2. **When** bấm "Tải danh sách kèm lộ trình", **Then** tải về tệp `.md` gồm vai trò, cấp, danh sách bổ sung CV và từng chặng của lộ trình đang hiện với dấu đã có; không có gì của CV.

### Kịch bản 3 - Giữ kỹ năng đã xác nhận, không giữ CV (AC7 của #119, #202)

1. **Given** đã xác nhận Java, **When** mở lại trang (không tải CV), **Then** khung bổ sung CV vẫn có Java và hồ sơ vẫn có `java`.
2. **Given** đã tải CV, **Then** `localStorage` và cookie không chứa văn bản hay tên tệp CV; câu trả lời nằm ở khóa `haido:cv-gaps`.
3. **Given** bấm "Xóa dữ liệu đã lưu", **Then** câu trả lời và khung bổ sung CV mất, `localStorage` rỗng.

Các AC còn lại của #119 (đồng ý trước khi tải, 15 giây và từng bước, CV scan, trần cỡ) thuộc các task chưa làm trong đợt này.

Đợt 2026-12-08 (#326, #211): sửa `web/tests/advisor-compare-share.test.tsx`, `web/tests/cv-gap-triage.test.tsx` — chỉ đổi tên test (thêm mã FR-14 / AD-23 cho #211), thân test không đổi. Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `web/app/components/advisor/cv-advisor-form.tsx`: khi lỗi là `cv_unreadable`, dưới thông báo có lời mời chọn tệp khác và link tới `/ho-so-ky-nang?role=&level=`.
- `web/tests/advisor-cv-roadmap.test.tsx`: thêm test cho lời mời khi CV scan (#196) và dòng tiến trình theo từng khung stream (#203).
- `web/tests/cv-gap-triage.test.tsx`: thêm test câu đồng ý, bảng `cv_gaps` và sao chép thành công (#204); hàm dựng envelope nhận thêm cờ `withGaps`, test cũ không đổi.

Không AC nào của story đổi nghĩa. AC "CV scan báo trong 1 giây, mời tệp khác hoặc danh sách kỹ năng #120" nay có test (#196); AC "trong 15 giây, thấy từng bước" có hạn tổng và test (#203); bảng ánh xạ AC sang test ở `specs/204-kiem-thu-cv-rieng-tu/spec.md`.