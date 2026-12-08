# Red–Green

## RED 2026-12-06

pytest tests/api/test_fr12_cv_gaps.py: 3 failed, 1 passed. Thiếu cv_gaps và stream; lỗi chưa đồng ý vẫn trả 400.

## GREEN cục bộ 2026-12-07

Test cấu hình schema, ánh xạ CV và đường dự phòng đã qua bằng mô hình giả lập. Cần xác nhận nhà cung cấp thật.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`advisor_service`, `extract/advisor.py`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `haido_api/advisor_service.py`: lần chờ mô hình bị chặn trong hạn tổng 15 giây (`model_wait_seconds`) và ghi log `advisor_roadmap_elapsed_ms` không kèm chữ CV.
- `web/tests/advisor-cv-roadmap.test.tsx`: thêm test cho lời mời khi CV scan (#196) và dòng tiến trình theo từng khung stream (#203).

Hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/196-doc-cv-phat-hien-scan/tdd.md`, `specs/203-tien-trinh-cv/tdd.md`, `specs/204-kiem-thu-cv-rieng-tu/tdd.md`.

## Đợt 2026-12-08 (#197, #108)

Lý do: làm thật hai AC của #197 (schema, guardrail của #108).

Lệnh: `uv run --frozen pytest -q tests/core/test_advisor_llm.py tests/core/test_gh108_cv_injection.py tests/api/test_gh350_cong_extract.py`

RED: `test_advisor_llm.py` 5 failed, 13 passed (thiếu `vocab_version`/token trên plan; chữ có số và từ cấm được nhận hoặc bị viết lại). `test_gh108_cv_injection.py` 12 failed, 16 passed (JSON đúng schema có số bịa hoặc mảnh prompt được nhận). `test_gh350_cong_extract.py` 4 failed, 9 passed (dấu vết thiếu trường; route tin dán hết ngân sách trả 502; tin dán chưa có token). Các test sai schema (6) và test ngân sách đường CV (2) qua ngay ở RED vì Pydantic strict và `reserve_usage` trong cổng đã có từ #350; giữ lại để chặn hồi quy. Test route cố vấn 429 cũng qua ngay.

GREEN: ba file trên cùng `tests/core/test_extract_gate.py`: 71 passed, 1 xfailed (route tin dán 429, chờ `haido_api/routes/posting.py`). Chi tiết lần chạy toàn bộ: `specs/108-cong-va-ngan-sach-mo-hinh/tdd.md`.
