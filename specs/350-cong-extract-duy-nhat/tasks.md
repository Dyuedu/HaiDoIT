# Tasks: Một cổng extract (#350)

## Phase 1: Tests (RED trước)

- [x] T001 [KB1, KB4] `tests/core/test_extract_gate.py`
- [x] T002 [KB1.7, KB2] `tests/api/test_gh350_cong_extract.py`

## Phase 2: Implementation (GREEN)

- [x] T003 [KB1] `config/extract.toml`, `haido_core/extract/gate.py`, `advisor.py`, `__init__.py`
- [x] T004 [KB1.7] `schemas/learning_path.py`, `advisor_service.py`, `web/lib/advisor-roadmap.ts`, `docs/api/openapi.json`
- [x] T005 [KB2] `haido_api/rate_limit.py`, `routes/market.py`, `web/app/api/[...path]/route.ts`, `deploy/compose.prod.yml`
- [x] T006 [KB3] `docs/decisions/nfr-15-loi-dan-co-van-bang-llm.md`
- [ ] T007 [KB3] Nhóm duyệt quyết định NFR-15 (mở issue `type:decision`)
- [x] T008 Ghi đợt mới vào `tdd.md` của `cv-advisor-roadmap`, #343, #216, #309
