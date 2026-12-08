# Đối chiếu CV với ô entry-level

Input: https://github.com/Dyuedu/HaiDoIT/issues/199

Status: In progress

## Scenarios

Kỹ năng ghi được trong CV tách khỏi hồ sơ đã lưu. Tỷ trọng đi cùng ô entry, tiến trình phản ánh bước thật.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `haido_api/advisor_service.py`: lần chờ mô hình bị chặn trong hạn tổng 15 giây (`model_wait_seconds`) và ghi log `advisor_roadmap_elapsed_ms` không kèm chữ CV.
- `web/tests/advisor-cv-roadmap.test.tsx`: thêm test cho lời mời khi CV scan (#196) và dòng tiến trình theo từng khung stream (#203).

Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#108, #197)

Đợt này sửa file mà issue này từng đụng: `haido_core/extract/advisor.py`: câu trả lời của mô hình có chữ số ngoài tên công nghệ, `%`, từ cấm của #108 AC3 hoặc mảnh system prompt bị bỏ cả câu (auto rơi về bộ dựng thị trường, llm ném `AdvisorGenerationError`) thay vì được viết lại; `RawAdvisorPlan` thêm `vocab_version`, `input_tokens`, `output_tokens`. Hành vi và AC của issue này không đổi.
