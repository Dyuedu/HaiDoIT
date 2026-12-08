# Red–Green

## RED 2026-12-06

pytest tests/api/test_fr12_cv_gaps.py: 3 failed, 1 passed. Thiếu cv_gaps và stream; lỗi chưa đồng ý vẫn trả 400.

## GREEN cục bộ 2026-12-07

Kiểm thử parser, dung lượng, dữ liệu định danh, stream lỗi và nội dung phản hồi. Cần kiểm log và dữ liệu triển khai thật.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`advisor_service`, `extract/advisor.py`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-08 (test từng AC của #119, chuỗi đánh dấu)

Lệnh: như `specs/196-doc-cv-phat-hien-scan/tdd.md`.

Hành vi: (1) câu đồng ý có "Không lưu CV", "Anthropic" và link `/chinh-sach-du-lieu`; (2) bảng `cv_gaps` có đúng ba dòng, cột "Trong CV"/"Còn thiếu" và tỷ trọng qua `formatPercent`, chỉ hai kỹ năng thiếu cần trả lời; (3) sao chép thành công: `navigator.clipboard.writeText("Java")`, nút thành "Đã sao chép", không hiện ô tự chép; (4) chuỗi đánh dấu, tên, email không có trong log DEBUG, tham số log, phản hồi JSON và từng event SSE; (5) với Postgres: không có trong mọi bảng `haido.*`.

RED 2026-12-08: các test #204 đều xanh ngay ở lần chạy đầu (pytest: 2 passed, 1 skipped do không có `HAIDO_TEST_DATABASE_URL`; vitest: 3 test mới passed). Đây là test bao phủ cho hành vi đã có (#195, #200-#202, #355), không có code mới cho #204; tổng của lần chạy RED chung là pytest 5 failed (thuộc #196, #203), vitest 1 failed (thuộc #196).

GREEN 2026-12-08: vẫn xanh sau code của #196 và #203 (pytest 83 passed, 1 skipped; vitest 17 passed). Test quét bảng chưa chạy thật trên máy này.


## Đợt 2026-12-08 (#108, #197)

Đợt này sửa file mà issue này từng đụng: `haido_core/extract/advisor.py`: câu trả lời của mô hình có chữ số ngoài tên công nghệ, `%`, từ cấm của #108 AC3 hoặc mảnh system prompt bị bỏ cả câu (auto rơi về bộ dựng thị trường, llm ném `AdvisorGenerationError`) thay vì được viết lại; `RawAdvisorPlan` thêm `vocab_version`, `input_tokens`, `output_tokens`. Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. RED/GREEN: `specs/108-cong-va-ngan-sach-mo-hinh/tdd.md`.

## Đợt 2026-12-08 (chạy với Postgres)

Chạy `test_gh204_bang_thu_nghiem_khong_chua_chu_cv` với `HAIDO_TEST_DATABASE_URL` (Postgres 18.6 Docker): RED 1 fail — 422 khi mở phiên vì thân mở phiên chỉ có 1 kỹ năng, schema đòi đúng 3 (lỗi của test, không phải của code). Sửa thân thành 3 kỹ năng: GREEN, quét mọi bảng `haido.*` không thấy chuỗi canary, tên hay email.
