# Tích hợp

- haido_api/advisor_service.py và schema learning_path
- haido_core/extract/advisor.py và config/extract.toml
- Web Cố vấn và proxy API
- tests/api/test_fr12_cv_gaps.py và web/tests/advisor-cv-roadmap.test.tsx

## Đợt 2026-12-08

- Code: `haido_api/advisor_service.py` (`RUN_BUDGET_SECONDS`, `POST_MODEL_RESERVE_SECONDS`, `model_wait_seconds`, log `advisor_roadmap_elapsed_ms`).
- Test mới: `tests/api/test_gh203_cv_15_giay.py`; thêm test bước tiến trình ở `web/tests/advisor-cv-roadmap.test.tsx`.
