# Đọc CV bằng cổng Claude

Input: https://github.com/Dyuedu/HaiDoIT/issues/197

Status: In progress

## Scenarios

Schema buộc phản hồi có dạng chuẩn. Phản hồi sai bị loại trước khi hóa thành lộ trình. Cổng nhận văn bản đã che và hạn tổng.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `haido_api/advisor_service.py`: lần chờ mô hình bị chặn trong hạn tổng 15 giây (`model_wait_seconds`) và ghi log `advisor_roadmap_elapsed_ms` không kèm chữ CV.
- `web/tests/advisor-cv-roadmap.test.tsx`: thêm test cho lời mời khi CV scan (#196) và dòng tiến trình theo từng khung stream (#203).

Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#197, #108)

**AC1 — schema.** Given câu trả lời của mô hình không phải JSON, thừa khóa hoặc sai kiểu, When `generate_advisor_roadmap` kiểm bằng `_ModelReply` (Pydantic strict, `extra=forbid`), Then câu trả lời bị bỏ: chế độ `auto` rơi về bộ dựng thị trường, không có `model_id`/`prompt_version`/`config_version`; chế độ `llm` ném `AdvisorGenerationError`. Chữ model viết có số ngoài tên công nghệ, từ cấm hoặc mảnh prompt (#108 AC3, AC4) cũng bị bỏ như vậy.

**AC2 — qua guardrail của #108.** Given ngân sách đã hết, When đường CV gọi cổng thật (không có `llm_caller`), Then `reserve_usage` ném `BudgetExhausted` trước khi gửi yêu cầu, lỗi đi thẳng lên và route cố vấn trả 429 `model_budget_exhausted`. Kết quả mang `vocab_version` và số token của cổng (`RawAdvisorPlan`); log không có chữ CV.

Status (2026-12-08): AC1, AC2 có test xanh. `ExtractTrace` của response đã có trường `vocab_version`, `input_tokens`, `output_tokens`, nhưng token còn `null` cho tới khi `haido_api/advisor_service.py` truyền `plan.input_tokens`/`plan.output_tokens`.
