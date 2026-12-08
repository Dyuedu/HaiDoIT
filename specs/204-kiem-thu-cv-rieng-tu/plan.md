# Tích hợp

- haido_api/advisor_service.py và schema learning_path
- haido_core/extract/advisor.py và config/extract.toml
- Web Cố vấn và proxy API
- tests/api/test_fr12_cv_gaps.py và web/tests/advisor-cv-roadmap.test.tsx

## Đợt 2026-12-08

- Test mới: `tests/api/test_gh204_cv_rieng_tu.py` (JSON, stream, bảng `haido.*` khi có Postgres).
- Test thêm: `web/tests/cv-gap-triage.test.tsx` (câu đồng ý, bảng `cv_gaps`, sao chép thành công).
- Code liên quan đợt này nằm ở #196 và #203 (`cv_parser.py`, `advisor_service.py`, `cv-advisor-form.tsx`).
