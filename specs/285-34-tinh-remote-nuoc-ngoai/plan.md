# Implementation Plan: Đếm theo 34 tỉnh, thành, cộng Remote và Nước ngoài

**Branch**: `gh-285-34-tinh` (tách từ `gh-284-them-vai-tro`; PR #287, #288 chưa merge) | **Date**: 2026-11-13 | **Spec**: [spec.md](spec.md)

## Summary

Nơi làm việc phân loại ở `ingest`: tỉnh trong trường `location` (tên mới, tên cũ, thành phố, huyện hay gặp → 34 tỉnh, thành), rồi nước ngoài, rồi tỉnh và nước ngoài trong dòng địa chỉ của JD, rồi remote. Lưu vào `job_posting_facts.city` (migration 0008). Bảng tỉnh nằm ở `config/classify.toml`, mã và nhãn ở `[labels.city]` của `config/rules.toml`. `aggregate_city_shares` chỉ ghi hàng của nơi có tin, cộng `always_cities`. Web thêm nhãn 34 tỉnh, chú thích là Remote, Nước ngoài, Không xác định, bảng liệt kê các tỉnh còn lại theo số tin.

## Technical Context

**Language/Version**: Python 3.13; TypeScript 5, Next.js 16, React 19. Không thêm gói.

**Storage**: migration `0008_haido_fact_city` (cột `city` text, null). `stat_*` không đổi cột; số hàng phụ thuộc số nơi có tin.

**Testing**: pytest (Postgres), vitest, lint, tsc, build; Chrome headless ở 360px.

**Constraints**: không đọc JD ngoài bộ nhớ; tỷ trọng mỗi bộ lọc cộng bằng 1; API không đếm (AD-5); web không cộng chia (AD-22) — web chỉ sắp dòng theo `n` đã có.

## Constitution Check

- AD-2: không thêm phép; phép 6 thêm đầu vào `address_text`; `REGISTRY.md` ghi rõ.
- AD-10: bảng tỉnh và `always_cities` là config có phiên bản.
- AD-17: nơi dưới 30 tin làm mờ qua `suppression_for`.
- AD-25: một head Alembic.

## Project Structure

```text
config/rules.toml, config/classify.toml
haido_core/config.py                       (mã nơi từ config, always_cities, bảng nơi của classify)
haido_core/domain/registry.py, REGISTRY.md (PostingFacts.address_text)
haido_core/domain/posting_text.py          (address_text)
haido_core/domain/classify.py              (_city mới)
haido_core/domain/aggregate.py             (always_cities, bỏ hàng 0)
haido_core/db/tables.py, migrations/0008_haido_fact_city.py, snapshot_store.py
haido_core/steps/ingest.py, steps/aggregate.py
haido_api/fixtures/fake_market.json, web/tests/fixtures/*.json
web/lib/labels.ts, web/lib/city-shares-view.ts
tests/domain/test_gh285_city.py, tests/domain/test_gh285_aggregate_sparse.py,
tests/steps/test_gh285_ingest_city.py, tests/db/test_gh285_fact_city.py,
tests/deploy/test_gh285_noi_khop_config.py, web/tests/fr33-provinces.test.tsx   (mới)
```

## Spec của issue cũ bị đụng

- `classify.py`, `ingest.py`, `aggregate.py`, `classify.toml`: #283; `rules.toml`, `labels.ts`, bản giả: #284, #163, #280, #144; `aggregate.py` (domain): #93 (không có `specs/`), #100, #163, #280.
- #112 (không có `specs/`): AC "Other appears only in the legend" không còn đối tượng; ghi trong mô tả PR và báo người dùng.

## Cập nhật 2026-11-13 theo #293

`web/lib/labels.ts` chỉ sửa chú thích ("chip", "nút" thành "lựa chọn"); `web/tests/fr33-map-screen.test.tsx` đổi cách chọn vai trò từ chip sang `<select>`. Không đổi hành vi của #285. Xem `specs/293-bo-loc-dropdown/`.

## Ghi chú 2026-11-15 (gộp main vào #212)

Gộp main vào nhánh #212: `haido_api/fixtures/fake_market.json` (`skill_rates`: `pandas`, `spark`, `airflow` trở lại, thêm hai hàng null_data ở `data_engineer/entry`) đổi; `cells`, `city_shares`, `newcomer_roles` không đổi. Không AC nào của issue này đổi.


## Cập nhật 2026-11-16 theo #101

File của issue này bị sửa: `haido_core/steps/ingest.py` (dữ kiện mang thêm `vocab_version`; nhãn thành phố không đổi), `haido_core/steps/aggregate.py`, `haido_core/db/snapshot_store.py` (`FactVersion` có trường mới ở cuối, sau `city`), `haido_core/db/tables.py`.

`tests/db/test_gh285_fact_city.py` đổi kỳ vọng head Alembic từ 0008 sang 0009. Hành vi và AC của issue này không đổi. Xem `specs/101-ty-le-ky-nang/`.

**Cập nhật 2026-11-27 (#230)**: các file sau của issue này được #230 sửa thêm, hành vi không đổi: `config/rules.toml`, `haido_api/fixtures/fake_market.json`, `haido_core/config.py`, `tests/api/test_ad17_routes.py`, `tests/api/test_dat20_stat_market.py`, `tests/api/test_fr33_city_shares_level.py`, `tests/api/test_fr33_city_shares_years.py`, `tests/core/test_ad10_rules_config.py`, `tests/steps/test_dat20_api_end_to_end.py`, `tests/steps/test_gh284_aggregate_vai_tro_moi.py`. Xem `specs/230-hinh-soi-tin/plan.md`.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `config/classify.toml` (thêm mục `[languages]`, `classify_version` thành `classify-2026-12-07.1`); `config/rules.toml` (`config_version` thành `2026-12-07.1`); `haido_api/fixtures/fake_market.json` (thêm khối `language_shares`); `haido_core/config.py` (đọc mục `[languages]` vào `ClassifyConfig`); `haido_core/db/snapshot_store.py` (ghi và đọc `stat_language_shares`, đọc cột `languages`); `haido_core/db/tables.py` (thêm cột `job_posting_facts.languages` và bảng `stat_language_shares`); `haido_core/domain/classify.py` (`ClassifyConfig` có thêm trường `languages`); `haido_core/steps/aggregate.py` (ghi `stat_language_shares`); `haido_core/steps/ingest.py` (lưu nhãn `languages` của tin); `web/lib/city-shares.ts` (thêm `language_share` vào `MeasureKind`). Test riêng của issue này (file do issue này thêm) đổi: `tests/db/test_gh285_fact_city.py` (head Alembic mong đợi thành `0012_haido_language_shares`). Test dùng chung mà issue này từng đụng và #115 đổi: `tests/api/test_ad17_routes.py` (thêm `/api/v1/language-shares` vào danh sách route và sửa cách lấy mẫu số theo kiểu số); `tests/core/test_ad10_rules_config.py` (`config_version` mong đợi thành `2026-12-07.1`); `tests/db/test_ad4_snapshot_schema.py` (thêm `stat_language_shares` vào tập bảng mong đợi); `tests/db/test_dat20_stat_tables.py` (head Alembic mong đợi thành `0012_haido_language_shares`); `tests/db/test_fr33_stat_city_shares_level.py` (head Alembic mong đợi thành `0012_haido_language_shares`); `tests/db/test_fr33_stat_years.py` (head Alembic mong đợi thành `0012_haido_language_shares`); `tests/db/test_gh283_facts_labels.py` (head Alembic mong đợi thành `0012_haido_language_shares`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `haido_api/fixtures/fake_market.json` (thêm khóa `skill_pairs` và cập nhật `_note`); `haido_core/db/snapshot_store.py` (ghi `stat_skill_pairs` trong `replace_stats`); `haido_core/db/tables.py` (thêm bảng `stat_skill_pairs`); `haido_core/steps/aggregate.py` (gọi `aggregate_skill_pairs` và ghi `stat_skill_pairs`) | file test: `tests/api/test_ad17_routes.py` (thêm `/api/v1/skill-pairs` vào danh sách route và mẫu cỡ riêng của `pair_share`); `tests/db/test_ad4_snapshot_schema.py` (thêm `stat_skill_pairs` vào tập bảng mong đợi); `tests/db/test_dat20_stat_tables.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_fr33_stat_city_shares_level.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_fr33_stat_years.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_gh283_facts_labels.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_gh285_fact_city.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117, web): #117 sửa file web mà issue này từng đụng (theo plan, tasks hoặc `git log`): `web/lib/city-shares.ts` (thêm `"pair_share"` vào `MeasureKind` (chỉ thêm)). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `haido_api/fixtures/fake_market.json` (thêm khóa `level_ladder`); `tests/api/test_ad17_routes.py` (thêm `/api/v1/level-ladder` vào danh sách route và yêu cầu AD-17). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `haido_api/fixtures/fake_market.json`, `haido_core/config.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/steps/aggregate.py`, `haido_core/steps/ingest.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
