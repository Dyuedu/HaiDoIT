# Tasks: Lương đăng tuyển theo cấp (#191)

Task test đứng trước task code.

- [x] T001 Viết test bộ giải (`test_gh191_salary_parser.py`), cấu hình (`test_ad10_rules_config.py`), migration (`test_gh191_salary_columns.py`). Chạy, ghi RED.
- [x] T002 Viết test `ingest` và đường làm mới tin cũ (`test_gh191_salary_ingest.py`), `aggregate` (`test_gh191_aggregate_salary_step.py`), phân bố thuần (`test_gh191_posting_distributions_salary.py`), D3 và `market.salary` có số (`test_gh191_market_salary_end_to_end.py`). Chạy, ghi RED.
- [x] T003 Viết test API: dựng `pay` (`test_gh191_level_pay_builder.py`), bản giả và thật (`test_gh191_level_pay.py`), AD-7, allowlist `Ordinal`. Chạy, ghi RED.
- [x] T004 `haido_core/domain/salary.py`, `[salary]` ở `rules.toml`, `SalaryConfig` ở `config.py`.
- [x] T005 Migration 0019, `tables.py`, `snapshot_store.py`, `scraper_source.py`, `ingest.py` (lưu lương, làm mới theo `salary_version`).
- [x] T006 `population.py`, `posting_distributions.py`, `aggregate.py`: thước `salary`.
- [x] T007 Schema `LadderPay`, `build_level_ladder`, `StatMarket._ladder_salary`, `FakeMarket` và `fake_market.json`, `salary_percentiles` dùng chung với #125.
- [x] T008 Sửa test cũ chịu ảnh hưởng (head 0019, danh sách cột, `n_by_measure`, allowlist); sinh lại `openapi.json`, `envelope-meta.md`, fixture web.
- [x] T009 Chạy ba bộ test, `ruff`, cổng kiểm, alembic một head; ghi GREEN.
- [x] T010 Ghi đợt "2026-12-09 (#191)" vào spec, plan, tdd của các issue đã đụng file chung; cập nhật `specs/118-bac-thang-cap-bac/`.
- [x] T011 Web: test trước (`web/tests/gh191-level-ladder-pay.test.tsx`, RED 18/20), rồi `level-ladder.ts`, `level-ladder-view.ts`, `level-ladder-screen.tsx`: cột lương ở bảng cấp và ghi chú. Ghi GREEN ở `tdd.md`, mục Web.

## Đợt sửa theo review (2026-12-09)

- [x] T012 Test trước: một giá trị khi low = high, ghi chú đơn vị và USD, `data-pay-note` miễn AC5 (`gh191-level-ladder-pay.test.tsx`, `gh118-level-ladder-view.test.ts`); cận dưới 0 và ghim `salary-1` (`test_gh191_salary_parser.py`); 404 khi snapshot chưa có phân bố (`test_gh191_level_pay.py`); `salary` tường minh (`test_gh191_salary_ingest.py`). Chạy, ghi RED.
- [x] T013 Code: `level-ladder-view.ts`, `level-ladder-screen.tsx`, `salary.py`, `stat_market.py`, `ingest.py`, `evaluate.py`; sửa docstring `posting_distributions.py`, `envelope-meta.md`.
- [x] T014 Cập nhật spec (Status, quyết định 6, 7, 11, 12, 13, giới hạn đã biết, Scenario 7), plan, `specs/118-bac-thang-cap-bac/`. Chạy đủ bộ, ghi GREEN.

## Đợt 2026-12-10: Soi tin theo DEC-10

- [x] T015 Test trước: `test_gh191_soi_tin_pay.py`, `gh191-soi-tin-pay.test.tsx`. Chạy, ghi RED.
- [x] T016 Code API: `median`, `posting_salary_band`, `upto_factor` từ cấu hình, trần D3; sinh lại openapi.
- [x] T017 Code web: `posting.ts`, `market-comparison-view.ts`, `market-comparison.tsx`; sinh lại fixture `posting-check-*.json`.
- [x] T018 Ghi đợt 2026-12-10 vào spec, plan, tdd của các issue đã đụng file chung. Chạy đủ bộ, ghi GREEN.
- [x] T019 Vòng sửa review 2026-12-10 (người dùng quyết một giá trị so sánh cho tin dán): viết lại test, chạy RED; `posting_salary_value`, `compared_vnd_month`, D3 theo giá trị so và nhãn D3, lương 0 là `not_numeric`, ghi chú lương riêng của Soi tin, `FakeMarket` dùng luật đã tiêm; sinh lại fixture và openapi; ghi RED/GREEN vào `tdd.md`.
