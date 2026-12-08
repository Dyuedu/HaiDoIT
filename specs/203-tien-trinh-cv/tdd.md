# Red–Green

## RED 2026-12-06

pytest tests/api/test_fr12_cv_gaps.py: 3 failed, 1 passed. Thiếu cv_gaps và stream; lỗi chưa đồng ý vẫn trả 400.

Vitest tests/advisor-cv-roadmap.test.tsx -t FR-12: 1 failed. Client chưa yêu cầu và đọc stream.

## GREEN cục bộ 2026-12-07

20 tệp tổng hợp qua proxy localhost, đường dự phòng, median 0,06 giây và max 1,47 giây. Cần đo Claude và giao diện staging.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`advisor_service`, `extract/advisor.py`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-08 (hạn 15 giây và đo thời gian)

Lệnh: `uv run --frozen pytest -q tests/core/test_cv_parser.py tests/api/test_gh196_cv_scan_nhanh.py tests/api/test_gh203_cv_15_giay.py tests/api/test_gh204_cv_rieng_tu.py tests/api/test_fr12_cv_gaps.py` và `cd web && npx vitest run tests/advisor-cv-roadmap.test.tsx tests/cv-gap-triage.test.tsx`.

Hành vi: (1) `RUN_BUDGET_SECONDS == 15` và mọi lần chờ mô hình cộng thời gian đã chạy và phần giữ lại không quá 15 giây; (2) mô hình giả chậm 0,3 giây vẫn trả `llm` dưới 15 giây; (3) mô hình giả treo: JSON và stream trả `market_fallback` trước 4 giây khi hạn tổng thu về 1,5 giây (cấu hình mô hình vẫn 14 giây); (4) một dòng log `advisor_roadmap_elapsed_ms=` không chứa chữ CV; (5) web: dòng tiến trình đổi theo từng khung stream.

RED 2026-12-08: pytest 5 failed, 15 passed, 1 skipped; 4 fail của #203: ba test `AttributeError` (chưa có `RUN_BUDGET_SECONDS`), test log không thấy dòng `advisor_roadmap_elapsed_ms` (0 dòng). Fail thứ năm thuộc #196. Vitest: test bước tiến trình của #203 đã xanh ở RED (màn đã đọc stream từ đợt 2026-12-07); fail duy nhất thuộc #196.

GREEN lần 1: 2 fail ở test mô hình treo, đo 5,04 giây: `TestClient` không dùng `with` đóng vòng lặp sự kiện sau mỗi request và chờ luồng mô hình còn treo. Sửa test dùng `with TestClient(...)` (giữ một vòng lặp như máy chủ thật), không sửa code.

GREEN 2026-12-08: pytest 83 passed, 1 skipped (thêm `test_advisor_roadmap.py`, `test_ad11_tai_cv_khong_file_tam.py`); hai test mô hình treo 1,11 và 1,05 giây. Vitest 17 passed; toàn bộ web 776 passed; tsc và ruff sạch.


## Đợt 2026-12-08 (#108, #197)

Đợt này sửa file mà issue này từng đụng: `haido_core/extract/advisor.py`: câu trả lời của mô hình có chữ số ngoài tên công nghệ, `%`, từ cấm của #108 AC3 hoặc mảnh system prompt bị bỏ cả câu (auto rơi về bộ dựng thị trường, llm ném `AdvisorGenerationError`) thay vì được viết lại; `RawAdvisorPlan` thêm `vocab_version`, `input_tokens`, `output_tokens`. Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. RED/GREEN: `specs/108-cong-va-ngan-sach-mo-hinh/tdd.md`.
