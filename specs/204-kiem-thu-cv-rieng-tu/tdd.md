# Red–Green

## RED 2026-12-06

pytest tests/api/test_fr12_cv_gaps.py: 3 failed, 1 passed. Thiếu cv_gaps và stream; lỗi chưa đồng ý vẫn trả 400.

## GREEN cục bộ 2026-12-07

Kiểm thử parser, dung lượng, dữ liệu định danh, stream lỗi và nội dung phản hồi. Cần kiểm log và dữ liệu triển khai thật.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`advisor_service`, `extract/advisor.py`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.
