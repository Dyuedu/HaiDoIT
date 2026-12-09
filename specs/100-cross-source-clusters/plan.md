# Implementation Plan: Gộp tin trùng chéo nguồn thành cụm

**Branch**: `gh-100-cum-cheo-nguon` | **Date**: 2026-11-10 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/100-cross-source-clusters/spec.md`

## Summary

Thêm hàm thuần gộp tin theo công ty và chức danh đã chuẩn hóa, chọn đại diện theo hạng nguồn rồi số trường rồi URL. Bước `aggregate` phát một `CountedPosting` mỗi cụm, `cluster_id` là id cụm, nhãn lấy từ đại diện, `last_seen` là ngày thấy gần nhất của các thành viên. `match_postings` là thân hàm của phép 7, đúng một thân trong `haido_core/domain/`.

## Technical Context

**Language/Version**: Python 3.13

**Primary Dependencies**: thư viện chuẩn, SQLAlchemy ở bước đọc URL tin. Không thêm gói.

**Storage**: schema `haido` hiện có. Không migration cho #100. (#163 thêm migration 0005 cho cột `seniority` của `stat_city_shares`; phép gộp cụm không đổi.)

**Testing**: `uv run pytest tests/domain/test_dat28_cluster.py` rồi `uv run pytest tests/domain tests/core/test_ad10_rules_config.py -q`

**Target Platform**: bước đêm trên VPS và test local

**Performance Goals**: một đêm vài nghìn tin, gộp trong bộ nhớ một lần

**Constraints**: phép dân số vẫn đếm `cluster_id`. Cổng AD-2 chỉ cho một thân `match_postings` trong `haido_core/domain/`. Không xóa tin. Không ghi spec vào `_bmad-output/`.

**Scale/Scope**: các tin có dòng vòng đời của một snapshot, sau khi bỏ nguồn `sources.excluded`

## Constitution Check

- Một thân hàm `match_postings` trong `haido_core/domain/matching.py`. Hàm gộp tên `collapse_clusters`, không lấy tên của tám phép.
- Quy tắc hạng nguồn nằm trong `config/rules.toml`, thiếu khóa thì lỗi tiếng Việt, không điền mặc định.
- Test mới phải đỏ trước khi có thân hàm.
- Tin thiếu khóa vẫn được đếm.

## Project Structure

### Documentation (this feature)

```text
specs/100-cross-source-clusters/
├── plan.md
├── research.md
├── data-model.md
├── spec.md
├── tasks.md
└── tdd.md
```

### Source Code (repository root)

```text
haido_core/domain/cluster.py
haido_core/domain/matching.py
haido_core/steps/aggregate.py
haido_core/config.py
haido_core/db/snapshot_store.py
config/rules.toml
haido_core/domain/aggregate.py        # #163: ô theo cấp bậc lọc được, vẫn đếm cụm
tests/domain/test_dat28_cluster.py
tests/steps/test_dat20_aggregate_step.py
tests/steps/test_fr33_aggregate_level_step.py   # #163: cụm đếm ở cấp của đại diện
```

**Structure Decision**: Hàm thuần nằm trong `haido_core/domain/`. Bước `aggregate` chỉ đọc dữ liệu, gọi hàm, rồi ghi số như hiện tại.

## Complexity Tracking

Không có vi phạm cần biện minh.


## Cập nhật 2026-11-16 theo #101

File của issue này bị sửa: `haido_core/steps/aggregate.py` (vòng gộp cụm đưa mỗi cụm một tin mang hợp kỹ năng của mọi thành viên trong cửa sổ; cách gộp cụm và chọn đại diện không đổi), `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`.

Test của issue này không phải sửa. `tests/db/test_dat20_stat_tables.py` (kiểm head Alembic, thuộc #93) đổi sang head 0009. Hành vi và AC của issue này không đổi. Xem `specs/101-ty-le-ky-nang/`.

**Cập nhật 2026-11-27 (#230)**: các file sau của issue này được #230 sửa thêm, hành vi không đổi: `config/rules.toml`, `haido_core/config.py`, `tests/core/test_ad10_rules_config.py`. Xem `specs/230-hinh-soi-tin/plan.md`.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `haido_core/config.py` (đọc mục `[languages]` vào `ClassifyConfig`); `haido_core/db/snapshot_store.py` (ghi và đọc `stat_language_shares`, đọc cột `languages`); `haido_core/db/tables.py` (thêm cột `job_posting_facts.languages` và bảng `stat_language_shares`); `haido_core/domain/population.py` (`CountedPosting` có thêm trường `languages`); `haido_core/steps/aggregate.py` (ghi `stat_language_shares`). Test riêng của issue này (file do issue này thêm) không đổi. Test dùng chung mà issue này từng đụng và #115 đổi: `tests/core/test_ad10_rules_config.py` (`config_version` mong đợi thành `2026-12-07.1`); `tests/db/test_dat20_stat_tables.py` (head Alembic mong đợi thành `0012_haido_language_shares`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `haido_core/db/snapshot_store.py` (ghi `stat_skill_pairs` trong `replace_stats`); `haido_core/db/tables.py` (thêm bảng `stat_skill_pairs`); `haido_core/steps/aggregate.py` (gọi `aggregate_skill_pairs` và ghi `stat_skill_pairs`) | file test: `tests/db/test_dat20_stat_tables.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `haido_core/config.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/population.py`, `haido_core/steps/aggregate.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
