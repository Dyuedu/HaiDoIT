# Tiến trình Cố vấn CV

Input: https://github.com/Dyuedu/HaiDoIT/issues/203

Status: Implemented, chờ review (2026-12-08). AC1 và AC2 có test xanh; đo Claude thật trên staging vẫn còn.

## Scenarios

Đầu đọc tương thích JSON cũ. Giao diện nhận từng bước và kết quả hoặc lỗi qua stream. Hạn tổng sau upload được đo ở staging.

## Đợt 2026-12-08: hạn tổng 15 giây và đo thời gian

- **AC1 (mỗi bước hiện khi đang chạy)**: **Given** API gửi lần lượt `reading`, `extracting`, `comparing` qua stream, **When** màn Cố vấn nhận từng khung, **Then** dòng "Tiến trình phân tích CV" đổi theo từng bước và biến mất khi có kết quả (`web/tests/advisor-cv-roadmap.test.tsx`, test "#203 dòng tiến trình...").
- **AC2 (một lần chạy CV đọc được xong trong 15 giây, có đo)**: `build_advisor_roadmap` đo bằng `perf_counter` từ lúc đọc tệp, ghi log `advisor_roadmap_elapsed_ms=<ms> mode=<chế độ>` (không có chữ của CV). Lần chờ mô hình bị chặn bởi `model_wait_seconds` = min(cấu hình, `RUN_BUDGET_SECONDS` 15 − `POST_MODEL_RESERVE_SECONDS` 1 − thời gian đã chạy); quá hạn thì dùng bộ dựng dự phòng. **Given** mô hình giả chậm dưới hạn, **Then** trả `llm` dưới 15 giây; **Given** mô hình giả treo quá hạn (test thu hạn tổng về 1,5 giây), **Then** JSON và stream đều trả `market_fallback` trong hạn.


## Đợt 2026-12-08 (#108, #197)

Đợt này sửa file mà issue này từng đụng: `haido_core/extract/advisor.py`: câu trả lời của mô hình có chữ số ngoài tên công nghệ, `%`, từ cấm của #108 AC3 hoặc mảnh system prompt bị bỏ cả câu (auto rơi về bộ dựng thị trường, llm ném `AdvisorGenerationError`) thay vì được viết lại; `RawAdvisorPlan` thêm `vocab_version`, `input_tokens`, `output_tokens`. Hành vi và AC của issue này không đổi.
