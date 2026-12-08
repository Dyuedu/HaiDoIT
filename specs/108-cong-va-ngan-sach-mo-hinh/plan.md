# Tích hợp

- Ledger dùng chung trong haido_core/extract_budget.py, migration 0015.
- Cổng Claude và đường scraper batch.
- tests/steps/test_fr12_extract_budget.py.

## Đợt 2026-12-08

- `haido_core/extract/gate.py`: `GateResponse` thêm `input_tokens`, `output_tokens` lấy từ `usage`.
- `haido_core/extract/advisor.py`: `_model_text_problems` (chữ số, từ cấm AC3, mảnh prompt) bỏ cả câu trả lời; `RawAdvisorPlan` thêm `vocab_version`, `input_tokens`, `output_tokens`.
- `haido_api/posting_read.py`, `haido_api/schemas/posting.py`: dấu vết tin dán thêm `input_tokens`, `output_tokens`.
- `haido_api/schemas/learning_path.py`: `ExtractTrace` thêm `vocab_version` (mặc định `seed_version()`), `input_tokens`, `output_tokens` (mặc định `null`).
- `docs/api/openapi.json`, `web/tests/fixtures/posting-read-*.json`: sinh lại.
- Test: `tests/core/test_extract_gate.py`, `tests/core/test_advisor_llm.py`, `tests/core/test_gh108_cv_injection.py` (mới), `tests/fixtures/cv_injection.json` (mới), `tests/api/test_gh350_cong_extract.py`.
- Cần người giữ file khác sửa: `haido_api/routes/posting.py` (re-raise `BudgetExhausted`/`BudgetUnavailable`), `haido_api/advisor_service.py` (truyền `plan.vocab_version`, `plan.input_tokens`, `plan.output_tokens` vào `ExtractTrace`), `tests/api/posting_samples.py` (thêm `input_tokens`, `output_tokens` vào `SCREEN_ONLY_FIELDS`), `web/lib/posting.ts` và `web/lib/advisor-roadmap.ts` (kiểu), `deploy/compose.prod.yml` (bật ledger).
