# Tasks: Kiểu làm việc của tin và tỷ trọng theo ô

**Input**: `specs/164-kieu-lam-viec/`

Test đứng trước code. Mỗi test mới phải đỏ trước khi có code (ghi trong tdd.md).

## Phase 1: Tests (RED)

- [x] T001 `tests/domain/test_gh164_work_model.py`: thứ tự ưu tiên (trường nguồn thắng chữ), từng loại cụm, remote cộng onsite là hybrid, không tín hiệu là unstated, dương tính giả
- [x] T002 `tests/domain/test_gh164_aggregate_work_model.py`: bốn số cộng bằng n ở mọi ô, ô thành phố, ô vai trò theo cấp, ô mốc số năm, mã lạ
- [x] T003 `tests/steps/test_gh164_work_model_steps.py` (Postgres): ingest lưu `work_model`, đổi `classify_version` thì phân loại lại cửa sổ, aggregate đếm NULL là unstated
- [x] T004 `tests/db/test_gh164_work_model_columns.py` (Postgres): cột, CHECK, hạ cấp; sửa các test "head duy nhất" sang 0011
- [x] T005 `tests/tools/test_gh164_ad7_work_model.py`: bốn số chỉ xuất hiện ở bước aggregate, kho, bảng, migration

## Phase 2: Implementation (GREEN)

- [x] T010 config (`classify.toml`, `config.py`)
- [x] T011 `registry.py`, `classify.py`, `REGISTRY.md`
- [x] T012 migration 0011, `tables.py`, `snapshot_store.py`, `scraper_source.py`, `ingest.py`
- [x] T013 `population.py`, `domain/aggregate.py`, `steps/aggregate.py`
- [x] T014 Sửa test cũ theo cột mới, head 0011, `config_version`; ghi trong tdd.md
- [x] T015 Chạy toàn bộ, ruff, cổng, `alembic heads`; mutant
- [x] T016 Cập nhật spec của các issue cũ đã đụng file (một dòng có ngày)

## Phase 3: Đợt review (2026-12-01)

- [x] T020 Test trước, chạy đỏ: phiên bản (`config_version`), bốn số NULL + CHECK, `aggregate` giữ `work_model` của dữ kiện cũ, luật chữ có ngữ cảnh, cấp nhóm `entry`, chỉ đổi `jobs.work_model`, cụm bất đồng
- [x] T021 `rules.toml` `config_version` + `classify_version`; sinh lại 7 fixture web; vitest
- [x] T022 Migration 0011 (cột NULL được + CHECK), `tables.py`, `snapshot_store.py`, `CellRow`
- [x] T023 `steps/aggregate.py`: không tính lại kiểu làm việc
- [x] T024 `classify.toml`, `config.py`, `classify.py`: mẫu có ngữ cảnh, mask theo biên chữ, hedge theo câu, xuyên dòng; đo trên 1.942 JD thật
- [x] T025 Cập nhật spec, data-model, plan, tdd và dòng trạng thái của các spec cũ
