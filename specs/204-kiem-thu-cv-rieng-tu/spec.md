# Kiểm thử CV và quyền riêng tư

Input: https://github.com/Dyuedu/HaiDoIT/issues/204

Status: Implemented, chờ review (2026-12-08). AC1 và AC2 có test xanh; quét bảng chạy khi có HAIDO_TEST_DATABASE_URL.

## Scenarios

Dùng CV tổng hợp, bảo vệ chuỗi đánh dấu trong bảng, log, event và file tạm. Kiểm toàn bộ #119.

## Đợt 2026-12-08: test cho từng AC của #119 và chuỗi đánh dấu

AC1 (một test cho mỗi AC của #119):

| AC của #119 | Test |
|---|---|
| Chặn tải khi chưa đồng ý; câu đồng ý nói gửi ra dịch vụ ngoài, "Không lưu CV", link chính sách (#129) | `web/tests/cv-gap-triage.test.tsx` "AC1: câu đồng ý...", `web/tests/advisor-cv-roadmap.test.tsx` "chặn gửi CV khi chưa đánh dấu đồng ý...", `tests/api/test_fr12_cv_gaps.py` (`cv_consent_required`) |
| Trong 15 giây, thấy từng bước, mỗi kỹ năng "Trong CV"/"Còn thiếu" kèm tỷ trọng entry | `cv-gap-triage.test.tsx` "AC2: bảng đối chiếu...", `tests/api/test_gh203_cv_15_giay.py`, test "#203 dòng tiến trình..." |
| Trả lời ba lựa chọn, đổi được | `cv-gap-triage.test.tsx` (#200) |
| "Đã biết" vào danh sách bổ sung CV, sao chép hoặc tải | `cv-gap-triage.test.tsx` "AC4: sao chép... Đã sao chép", test tải (#201) |
| CV scan báo trong 1 giây, có lý do, mời tệp khác hoặc #120 | `tests/core/test_cv_parser.py`, `tests/api/test_gh196_cv_scan_nhanh.py`, test "#196 CV scan..." |
| Tệp quá cỡ hoặc sai loại bị từ chối trước khi đọc, có nêu giới hạn | `tests/api/test_ad11_tai_cv_khong_file_tam.py` (#140), test "chặn tệp sai định dạng hoặc vượt quá 5 MB..." |
| Lần sau còn kỹ năng đã xác nhận, không còn CV | `cv-gap-triage.test.tsx` (#202) |

AC2 (không có chữ CV trong bảng, log hay event): **Given** một DOCX có chuỗi `CANARY-7f3a9c-HAIDO-CV`, họ tên và email giả (tên tệp cũng là chuỗi đánh dấu), **When** gửi ở chế độ JSON và stream với log DEBUG và mô hình giả trả JSON hỏng (đi nhánh log cảnh báo rồi dự phòng), **Then** chuỗi đánh dấu, tên, email không có trong log, tham số log, từng event SSE và phản hồi JSON; với Postgres test, mọi bảng của schema `haido` (gồm `eval_sessions`, `eval_events`) cũng không chứa (`tests/api/test_gh204_cv_rieng_tu.py`).


## Đợt 2026-12-08 (#108, #197)

Đợt này sửa file mà issue này từng đụng: `haido_core/extract/advisor.py`: câu trả lời của mô hình có chữ số ngoài tên công nghệ, `%`, từ cấm của #108 AC3 hoặc mảnh system prompt bị bỏ cả câu (auto rơi về bộ dựng thị trường, llm ném `AdvisorGenerationError`) thay vì được viết lại; `RawAdvisorPlan` thêm `vocab_version`, `input_tokens`, `output_tokens`. Hành vi và AC của issue này không đổi.
