# Feature Specification: Xóa định danh cá nhân khỏi văn bản CV trước khi gửi ra ngoài máy chủ

**Created**: 2026-12-02
**Status**: Xong (chờ review). Hồ sơ đánh giá tác động chuyển dữ liệu ra nước ngoài và trang chính sách là việc của nhóm, chưa làm.
**Input**: GitHub issue [#355](https://github.com/Dyuedu/HaiDoIT/issues/355) — Strip personal identifiers from CV text before it leaves the server. Phục vụ #119.

## Bối cảnh

Cố vấn gửi văn bản CV (tối đa 12.000 ký tự) qua cổng extract tới Anthropic (Mỹ) mà không lọc gì: họ tên, email, số điện thoại, địa chỉ, ngày sinh, số CCCD, link hồ sơ đi nguyên văn. Câu đồng ý chỉ nói "có thể gửi tới LLM khi bật khóa API". Người dùng chọn hướng xóa định danh trước khi gửi (2026-12-02).

## User Scenarios & Testing

### Kịch bản 1 - Văn bản gửi đi không còn định danh trực tiếp (AC1, AC2, AC6)

1. **Given** CV tiếng Việt có dòng đầu "NGUYỄN VĂN AN", email, ba số điện thoại (di động, +84, máy bàn có mã vùng trong ngoặc), link LinkedIn/GitHub, dòng "Họ và tên", "Ngày sinh", "Địa chỉ", "CCCD", **When** cố vấn gọi model, **Then** văn bản tới cổng extract không còn giá trị nào trong số đó; tên lặp lại ở chỗ khác trong CV cũng bị thay.
2. **Given** CV tiếng Anh có dòng đầu là họ tên, "Full name", "Date of birth", "Address", số điện thoại quốc tế, email có dấu `+`, link `www.`, **Then** tương tự.
3. Giá trị bị thay bằng nhãn: `[HỌ TÊN]`, `[EMAIL]`, `[SĐT]`, `[LINK]`, `[NGÀY SINH]`, `[ĐỊA CHỈ]`, `[SỐ GIẤY TỜ]`, `[NGÀY]` (ngày đầy đủ không có nhãn).

### Kịch bản 2 - Giữ phần cố vấn cần (AC3)

1. **Then** tên công nghệ, "Backend Developer", mốc tháng/năm (`06/2021 - 03/2023`, `01/2022 - present`), khoảng năm (`2019 - 2023`), "3 năm kinh nghiệm", "Python 3.12" còn nguyên.
2. **Given** model lỗi và rơi về bộ dựng thị trường, **Then** kỹ năng vẫn trích từ bản gốc trên RAM.

### Kịch bản 3 - Không lưu, không log giá trị (AC4)

1. **Then** hàm chỉ trả văn bản đã thay và số lượng theo loại; log chỉ có số lượng; không giá trị nào xuất hiện trong log.

### Kịch bản 4 - Câu đồng ý (AC5)

1. **Then** nhãn ô đồng ý nêu Anthropic (Mỹ) là nơi nhận và liệt kê các loại thông tin bị xóa trước khi gửi.

## Giới hạn đã biết

Không xóa tên trường, công ty, dự án; người quen vẫn có thể nhận ra người viết từ các chi tiết đó. Họ tên chỉ bắt được ở dòng đầu (2–5 từ, không có chữ nghề) hoặc sau nhãn; tên đặt chỗ khác mà không có nhãn sẽ lọt.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `web/app/components/advisor/cv-advisor-form.tsx`: khi lỗi là `cv_unreadable`, dưới thông báo có lời mời chọn tệp khác và link tới `/ho-so-ky-nang?role=&level=`.
- `web/tests/advisor-cv-roadmap.test.tsx`: thêm test cho lời mời khi CV scan (#196) và dòng tiến trình theo từng khung stream (#203).

Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#108, #197)

Đợt này sửa file mà issue này từng đụng: `haido_core/extract/advisor.py`: câu trả lời của mô hình có chữ số ngoài tên công nghệ, `%`, từ cấm của #108 AC3 hoặc mảnh system prompt bị bỏ cả câu (auto rơi về bộ dựng thị trường, llm ném `AdvisorGenerationError`) thay vì được viết lại; `RawAdvisorPlan` thêm `vocab_version`, `input_tokens`, `output_tokens`. Hành vi và AC của issue này không đổi.
