# Implementation Plan: Lương đăng tuyển theo cấp (#191)

**Spec**: `specs/191-luong-theo-cap/spec.md`

## Summary

Bộ giải chữ lương thuần (`salary.py`) chạy ở `ingest`; kho thêm hai cột; `aggregate` điền thước `salary` của `stat_posting_distributions`; API thêm `levels[].pay` đọc từ bảng đó và tính phân vị bằng chính hàm của `market.salary` (#125). Web (`level-ladder.ts` kiểm `pay`, `level-ladder-view.ts` dựng chữ, màn in cột lương và ghi chú) làm trong cùng thay đổi.

## Files

- Mới: `haido_core/domain/salary.py`, `haido_core/db/migrations/versions/0019_haido_fact_salary.py`.
- Cấu hình: `config/rules.toml` (bảng `[salary]`, `config_version` 2026-12-09.1), `haido_core/config.py` (`SalaryConfig`, `RulesConfig.salary`).
- Kho và ingest: `haido_core/db/scraper_source.py` (đọc `jobs.salary` vào `SourceFactsRow.salary_text`), `haido_core/db/tables.py`, `haido_core/db/snapshot_store.py` (`FactVersion`, `facts_at`, `insert_facts`, `stale_in_window`), `haido_core/steps/ingest.py` (`FactLabeler`, `PlannedFact`, `_refresh_labels`).
- Tổng hợp: `haido_core/domain/population.py` (`CountedPosting.salaries`), `haido_core/domain/posting_distributions.py` (thước `salary`), `haido_core/steps/aggregate.py`.
- API: `haido_core/domain/envelope.py` (hằng `SALARY`), `haido_api/schemas/market.py` (`LadderPay`, `LadderLevel.pay`, kiểm Envelope), `haido_api/posting_match.py` (`salary_percentiles`, dùng lại ở `_salary_part`), `haido_api/level_ladder.py`, `haido_api/stat_market.py` (`_ladder_salary`), `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`.
- Tài liệu và fixture: `docs/api/openapi.json` (sinh lại), `docs/api/envelope-meta.md`, `web/tests/fixtures/level-ladder-*.json` và `posting-check-*.json` (sinh lại: `config_version`).
- Test (mới): `tests/domain/test_gh191_salary_parser.py`, `tests/domain/test_gh191_posting_distributions_salary.py`, `tests/db/test_gh191_salary_columns.py`, `tests/steps/test_gh191_salary_ingest.py`, `tests/steps/test_gh191_aggregate_salary_step.py`, `tests/steps/test_gh191_market_salary_end_to_end.py`, `tests/api/test_gh191_level_pay_builder.py`, `tests/api/test_gh191_level_pay.py`.
- Test (sửa): `tests/core/test_ad10_rules_config.py`, `tests/db/*` (head 0019, danh sách cột), `tests/api/test_gh118_level_ladder*.py`, `tests/api/test_ad17_ordinal_allowlist.py`, `tests/api/test_ad17_routes.py`, `tests/api/test_ad17_web_fixtures.py` (chú thích), `tests/tools/test_gh118_ad7.py`, `tests/domain/test_gh125_posting_distributions.py`, `tests/steps/test_gh125_posting_distributions_step.py`.
- Web: `web/lib/level-ladder.ts`, `web/lib/level-ladder-view.ts`, `web/app/components/level-ladder/level-ladder-screen.tsx`; test `web/tests/gh191-level-ladder-pay.test.tsx`, `web/tests/gh118-level-ladder-screen.test.tsx`, `web/tests/gh118-level-ladder-view.test.ts`; fixture `web/tests/fixtures/level-ladder-*.json`, `posting-check-*.json`.
- Đợt sửa review (2026-12-09): `haido_core/domain/salary.py` (cận dưới 0), `haido_core/steps/ingest.py` (`FactLabeler` và `plan_ingest` nhận `salary` tường minh), `tools/classify_eval/evaluate.py`, `haido_api/stat_market.py` (404 khi snapshot chưa có phân bố), `haido_core/domain/posting_distributions.py` (docstring), `docs/api/envelope-meta.md`, `web/lib/level-ladder-view.ts` (ghi chú đơn vị, một giá trị khi low = high); test `tests/domain/test_gh191_salary_parser.py`, `tests/api/test_gh191_level_pay.py`, `tests/steps/test_gh191_salary_ingest.py`, `tests/steps/test_ad4_ingest.py`.

## Rủi ro đã xét

- Tin cũ: `salary_version` NULL làm `stale_in_window` coi là cũ, `ingest` làm mới sau một lượt; không cần backfill (xem `research.md` và `tdd.md`).
- Snapshot đã `published` bất biến: chỉ snapshot tạo sau lượt ingest đầu tiên có lương; snapshot cũ trước khi có hàng phân bố nào thì API trả 404 `unknown_cell` (quyết định 12 của spec), không in 0/30.
- Phân vị lương của `market.salary` giữ nguyên số (cùng hàm, cùng phép làm tròn).

## Đợt 2026-12-10: Soi tin theo DEC-10

- Code: `haido_api/schemas/posting.py` (`PostingSalaryComparison.median`, `compared_vnd_month`; `HighReqLowPayFact.compared_vnd_month`), `haido_api/posting_match.py` (`posting_salary_value` một giá trị so sánh bằng Decimal, `_position`, `_salary_part`, `build_market(upto_factor=)`), `haido_api/posting_market_signs.py`, `haido_api/posting_warnings.py` (D3 theo giá trị so), `haido_api/stat_market.py`, `haido_api/fake_market.py` (giữ `self._rules`), `docs/api/openapi.json` (sinh lại), `docs/api/envelope-meta.md`, `web/lib/posting.ts`, `web/lib/posting-signals.ts` (nhãn D3), `web/lib/market-comparison-view.ts` (ghi chú lương riêng, "so ở mức", "đến X"), `web/app/components/soi-tin/market-comparison.tsx`.
- Test: mới `tests/api/test_gh191_soi_tin_pay.py`, `web/tests/gh191-soi-tin-pay.test.tsx`; sửa `tests/api/test_gh125_market_signs.py`, `tests/api/test_fr31_gh126_posting_warnings.py`, `tests/api/test_ad17_ordinal_allowlist.py`, `tests/steps/test_gh191_market_salary_end_to_end.py`, `tests/api/posting_examples.py`, `tests/api/test_fr30_fr31_posting_ready_shapes.py`, `tests/api/test_gh387_gh389_posting_summary.py`, `web/tests/gh125-market-comparison.test.tsx`, `web/tests/fr30-fr31-posting-ready.test.ts`; fixture `web/tests/fixtures/posting-check-*.json` sinh lại (AD-17).
- Không đổi schema DB, không migration.
