# Tasks: Một cổng extract (#350)

## Phase 1: Tests (RED trước)

- [x] T001 [KB1, KB4] `tests/core/test_extract_gate.py`
- [x] T002 [KB1.7, KB2] `tests/api/test_gh350_cong_extract.py`

## Phase 2: Implementation (GREEN)

- [x] T003 [KB1] `config/extract.toml`, `haido_core/extract/gate.py`, `advisor.py`, `__init__.py`
- [x] T004 [KB1.7] `schemas/learning_path.py`, `advisor_service.py`, `web/lib/advisor-roadmap.ts`, `docs/api/openapi.json`
- [x] T005 [KB2] `haido_api/rate_limit.py`, `routes/market.py`, `web/app/api/[...path]/route.ts`, `deploy/compose.prod.yml`
- [x] T006 [KB3] `docs/decisions/nfr-15-loi-dan-co-van-bang-llm.md`
- [x] T007 [KB3] Chốt quyết định NFR-15: Haiku 5.5 (2026-12-02); `config/extract.toml` đổi model, `extract_config_version = "2026-12-02.2"`
- [x] T008 Ghi đợt mới vào `tdd.md` của `cv-advisor-roadmap`, #343, #216, #309

- [x] Đợt #232 (2026-12-06): cổng nhận schema đầu ra và bảng cấu hình con; xem `specs/232-doc-tin-mo-hinh/tasks.md`.
