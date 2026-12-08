# Tích hợp

- haido_api/advisor_service.py và schema learning_path
- haido_core/extract/advisor.py và config/extract.toml
- Web Cố vấn và proxy API
- tests/api/test_fr12_cv_gaps.py và web/tests/advisor-cv-roadmap.test.tsx


## Đợt 2026-12-08 (#197, #108)

- `haido_core/extract/advisor.py`: bỏ cả câu trả lời khi chữ model viết vi phạm (#108 AC3, AC4); `RawAdvisorPlan` thêm `vocab_version`, `input_tokens`, `output_tokens`.
- `haido_core/extract/gate.py`: `GateResponse` có số token.
- `haido_api/schemas/learning_path.py`: `ExtractTrace` thêm ba trường.
- Test: `tests/core/test_advisor_llm.py`, `tests/core/test_gh108_cv_injection.py`, `tests/fixtures/cv_injection.json`, `tests/api/test_gh350_cong_extract.py`.
