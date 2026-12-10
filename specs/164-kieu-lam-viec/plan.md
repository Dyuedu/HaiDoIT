# Implementation Plan: Kiểu làm việc của tin và tỷ trọng theo ô (#164)

**Input**: `specs/164-kieu-lam-viec/spec.md`

## Tóm tắt

Bộ phân loại (phép 6) trả thêm `work_model`; `ingest` lưu vào `job_posting_facts.work_model`; `aggregate` đếm bốn số (NULL cả bốn là chưa đo) cho mọi ô `stat_cells` bằng chính phép đếm cụm của `n`, chia theo kiểu làm việc. Không đổi API, không đổi web.

## File code sẽ sửa

- `config/classify.toml`: `classify_version`, `work_model_sources`, `hybrid_patterns`, `remote_patterns`, `onsite_patterns`, `work_model_masks`, `remote_hedges`. `config/rules.toml`: `config_version` (đợt review). `web/tests/fixtures/posting-check-*.json` (7 file): sinh lại.
- `haido_core/config.py`: nạp các khóa mới (bảng đóng `work_model_sources`).
- `haido_core/domain/registry.py`: `WORK_MODELS`, `Classification.work_model`, `PostingFacts.full_text`, `PostingFacts.source_work_model`.
- `haido_core/domain/classify.py`: `ClassifyConfig` và `RuleClassifier._work_model`.
- `haido_core/domain/REGISTRY.md`: phép 6 nay gồm kiểu làm việc.
- `haido_core/domain/population.py`: `CountedPosting.work_model`.
- `haido_core/domain/aggregate.py`: `CellRow` có bốn số; `_count_subset` đếm theo từng kiểu.
- `haido_core/db/scraper_source.py`: đọc `jobs.work_model`.
- `haido_core/db/tables.py`, `haido_core/db/snapshot_store.py`: cột mới; `FactVersion.work_model`; `replace_stats` ghi bốn số.
- `haido_core/db/migrations/versions/0011_haido_work_model.py` (mới).
- `haido_core/steps/ingest.py`: truyền JD đầy đủ và trường nguồn vào bộ phân loại, lưu `work_model`.
- `haido_core/steps/aggregate.py`: `_stored_or_fresh` luôn dùng `work_model` đã lưu (NULL là `unstated`, không tính lại) và `CountedPosting` mang `work_model`.

## File test

- Mới: `tests/domain/test_gh164_work_model.py`, `tests/domain/test_gh164_aggregate_work_model.py`, `tests/steps/test_gh164_work_model_steps.py`, `tests/db/test_gh164_work_model_columns.py`, `tests/tools/test_gh164_ad7_work_model.py`.
- Sửa theo head mới 0011: `tests/db/test_dat20_stat_tables.py`, `test_dat29_stat_skill_rates.py`, `test_fr33_stat_city_shares_level.py`, `test_fr33_stat_years.py`, `test_gh283_facts_labels.py`, `test_gh285_fact_city.py`. Sửa theo cột mới: `tests/db/test_ad4_snapshot_schema.py`, `tests/db/test_dat20_stat_tables.py`. Sửa theo trường mới của `PostingFacts`: `tests/domain/test_ad2_registry.py`.

## Rủi ro

- Hiệu năng: `aggregate` đếm thêm bốn phần; mỗi phần là tập con nên tổng công việc xấp xỉ gấp đôi phép đếm hiện có.
- Dương tính giả của cụm chữ: có test; danh sách `work_model_masks` và `remote_hedges` là nơi chỉnh khi thấy lỗi trên dữ liệu thật (đổi thì tăng `classify_version`).
- Đợt review 2026-12-01: sửa thêm `haido_core/domain/aggregate.py` (`CellRow` bốn số mặc định `None`), `tests/core/test_ad10_rules_config.py` (phiên bản), `tests/db/test_dat20_stat_tables.py` (bốn cột NULL được), `tests/domain/test_gh164_work_model.py` (ngữ cảnh làm việc), `tests/db/test_gh164_work_model_columns.py`, `tests/steps/test_gh164_work_model_steps.py`.

## Đợt (2026-12-04): gọn gốc repo của #369

`tests/tools/test_gh164_ad7_work_model.py` bỏ `haido_pipeline` khỏi danh sách thư mục quét, vì #369 xoá thư mục đó. Phạm vi kiểm AD-7 không đổi (thư mục đã rỗng). Không đổi hành vi hay AC của issue này.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `config/classify.toml` (thêm mục `[languages]`, `classify_version` thành `classify-2026-12-07.1`); `config/rules.toml` (`config_version` thành `2026-12-07.1`); `haido_core/config.py` (đọc mục `[languages]` vào `ClassifyConfig`); `haido_core/db/snapshot_store.py` (ghi và đọc `stat_language_shares`, đọc cột `languages`); `haido_core/db/tables.py` (thêm cột `job_posting_facts.languages` và bảng `stat_language_shares`); `haido_core/domain/classify.py` (`ClassifyConfig` có thêm trường `languages`); `haido_core/domain/population.py` (`CountedPosting` có thêm trường `languages`); `haido_core/steps/aggregate.py` (ghi `stat_language_shares`); `haido_core/steps/ingest.py` (lưu nhãn `languages` của tin). Test riêng của issue này (file do issue này thêm) đổi: `tests/db/test_gh164_work_model_columns.py` (head Alembic mong đợi thành `0012_haido_language_shares`). Test dùng chung mà issue này từng đụng và #115 đổi: `tests/core/test_ad10_rules_config.py` (`config_version` mong đợi thành `2026-12-07.1`); `tests/db/test_ad4_snapshot_schema.py` (thêm `stat_language_shares` vào tập bảng mong đợi); `tests/db/test_dat20_stat_tables.py` (head Alembic mong đợi thành `0012_haido_language_shares`); `tests/db/test_dat29_stat_skill_rates.py` (head Alembic mong đợi thành `0012_haido_language_shares`); `tests/db/test_fr33_stat_city_shares_level.py` (head Alembic mong đợi thành `0012_haido_language_shares`); `tests/db/test_fr33_stat_years.py` (head Alembic mong đợi thành `0012_haido_language_shares`); `tests/db/test_gh283_facts_labels.py` (head Alembic mong đợi thành `0012_haido_language_shares`); `tests/db/test_gh285_fact_city.py` (head Alembic mong đợi thành `0012_haido_language_shares`); `web/tests/fixtures/posting-check-backend.intern-have.json` (`config_version` trong fixture thành `2026-12-07.1`); `web/tests/fixtures/posting-check-backend.junior-have.json` (`config_version` trong fixture thành `2026-12-07.1`); `web/tests/fixtures/posting-check-backend.junior.json` (`config_version` trong fixture thành `2026-12-07.1`); `web/tests/fixtures/posting-check-backend.unknown-fee.json` (`config_version` trong fixture thành `2026-12-07.1`); `web/tests/fixtures/posting-check-data_engineer.entry-have.json` (`config_version` trong fixture thành `2026-12-07.1`); `web/tests/fixtures/posting-check-ready-full.json` (`config_version` trong fixture thành `2026-12-07.1`); `web/tests/fixtures/posting-check-ready-sparse.json` (`config_version` trong fixture thành `2026-12-07.1`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `haido_core/db/snapshot_store.py` (ghi `stat_skill_pairs` trong `replace_stats`); `haido_core/db/tables.py` (thêm bảng `stat_skill_pairs`); `haido_core/steps/aggregate.py` (gọi `aggregate_skill_pairs` và ghi `stat_skill_pairs`) | file test: `tests/db/test_ad4_snapshot_schema.py` (thêm `stat_skill_pairs` vào tập bảng mong đợi); `tests/db/test_dat20_stat_tables.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_dat29_stat_skill_rates.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_fr33_stat_city_shares_level.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_fr33_stat_years.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_gh164_work_model_columns.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_gh283_facts_labels.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_gh285_fact_city.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `haido_core/config.py`, `haido_core/db/scraper_source.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/population.py`, `haido_core/steps/aggregate.py`, `haido_core/steps/ingest.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
