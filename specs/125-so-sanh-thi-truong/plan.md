# Implementation Plan: #125 So với tin tương tự

**Spec**: `specs/125-so-sanh-thi-truong/spec.md`

## Tóm tắt

Điền mục `market` (hình đã chốt ở #230) bằng một hàm dựng chung `build_market`; nguồn chỉ đưa phân bố của ô. Phép 5 (phân vị, mốc, khoảng tin cậy) có thân hàm duy nhất ở domain. Bản giả có phân bố; bản thật chờ bảng phân bố của bước tổng hợp.

## File code

| File | Thay đổi |
|---|---|
| `haido_core/domain/percentiles.py` (mới) | Phép 5: `PercentileCalculator.percentiles`, `percentile_rank`, `quantile`, bootstrap tất định |
| `haido_core/domain/REGISTRY.md` | Ghi phép 5 đã có thân hàm |
| `haido_api/posting_match.py` | `MarketSample`, `build_market`, `convert_salary` |
| `haido_api/fake_market.py` | `posting_check` gọi `build_market`; `_posting_sample` rải `n_by_measure` lên hình |
| `haido_api/fixtures/fake_posting_market.json` (mới) | Hình phân bố và tỷ giá giả |
| `haido_api/schemas/posting.py` | Chỉ docstring của `PostingMarket` (không đổi hình) |
| `docs/api/openapi.json` | Sinh lại (mô tả) |
| `web/lib/market-comparison-view.ts` (mới) | Hàm thuần: envelope → dòng của bảng |
| `web/app/components/soi-tin/market-comparison.tsx` (mới) | Mục "So với tin tương tự" |
| `web/tests/fixtures/posting-check-*.json` | Sinh lại từ API giả; thêm `backend.junior-market`, `backend.intern-market` |

Không sửa: `haido_api/stat_market.py` (vẫn `not_ready`), `web/lib/posting.ts` (kiểu và bộ kiểm của hình `ready` đã có từ #230), `soi-tin-screen.tsx`, `match-result.tsx` (người điều phối nối component).

## File test

| File | Nội dung |
|---|---|
| `tests/domain/test_ad26_gh105_phan_vi.py` (mới) | Phép 5 |
| `tests/api/test_fr30_gh125_so_sanh_thi_truong.py` (mới) | AC1 đến AC5 qua `build_market` và qua API giả |
| `tests/api/test_ad17_web_fixtures.py` | Hai ca fixture mới |
| `tests/api/test_fr28_posting_check.py`, `test_ad22_posting_check_query.py`, `test_fr30_fr31_posting_ready_shapes.py` | Bỏ giả định "bản giả luôn `not_ready`" |
| `web/tests/gh125-market-comparison.test.tsx` (mới) | AC1 đến AC5, DEC-6, từ cấm |
| `web/tests/fr28-posting-fixture.test.ts`, `web/tests/fr30-fr31-posting-ready.test.ts` | Như trên, phía web |

## Đợt 2026-12-08: nguồn `stat`

| File | Thay đổi |
|---|---|
| `haido_core/db/migrations/versions/0018_haido_posting_distributions.py` (mới) | Bảng `stat_posting_distributions` |
| `haido_core/db/tables.py` | Khai báo bảng |
| `haido_core/db/snapshot_store.py` | `replace_stats(..., posting_distributions=...)`: kiểm tổng, xóa, ghi |
| `haido_core/domain/posting_distributions.py` (mới) | `aggregate_posting_distributions` (hàm thuần) |
| `haido_core/steps/aggregate.py` | Gọi hàm trên, ghi cùng transaction, `AggregateResult.posting_distributions` |
| `haido_api/posting_market_signs.py` (mới) | `market_sign_inputs` cho D1, D3 |
| `haido_api/stat_market.py` | `posting_check` đọc bảng → `MarketSample` → `build_market`; `build_warnings(market=...)` |
| `haido_api/fake_market.py` | Chỉ đối số `market=` của `build_warnings` (và import) |

Test: `tests/domain/test_gh125_posting_distributions.py`, `tests/db/test_gh125_stat_posting_distributions_table.py`, `tests/steps/test_gh125_posting_distributions_step.py`, `tests/api/test_gh125_so_sanh_thi_truong_stat.py`, `tests/api/test_gh125_market_signs.py` (mới); head Alembic `0017` → `0018` trong `tests/db/test_dat20_stat_tables.py`, `test_dat29_stat_skill_rates.py`, `test_fr33_stat_city_shares_level.py`, `test_fr33_stat_years.py`, `test_gh115_language_columns.py`, `test_gh164_work_model_columns.py`, `test_gh283_facts_labels.py`, `test_gh285_fact_city.py`, `test_gh117_skill_pairs_table.py`; `test_ad4_snapshot_schema.py` thêm bảng.

Không sửa: `haido_api/posting_match.py`, `haido_api/routes/`, `web/` (tác nhân khác).

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/posting_match.py`, `haido_api/stat_market.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/posting_distributions.py`, `haido_core/steps/aggregate.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi thay đổi nhưng AC không đổi: thước `salary` của `stat_posting_distributions` nay có hàng (lương đã giải ở `ingest`, #191), nên `market.salary` ở nguồn `stat` là `compared` khi ô có từ 30 cụm ghi lương, thay vì luôn "chưa đủ dữ liệu (0/30 tin ghi lương)"; dưới 30 vẫn như cũ. Các câu ở đợt 2026-12-08 nói "kho chưa lưu lương" chỉ đúng tới #191. Phân vị lương của `market.salary` nay gọi `salary_percentiles` (cùng số, cùng phép làm tròn). Test: `tests/steps/test_gh191_market_salary_end_to_end.py`, `tests/api/test_gh191_level_pay_builder.py` (so với `build_market`). Xem `specs/191-luong-theo-cap/plan.md`.

## Đợt 2026-12-10 (#191)

- API: `haido_api/schemas/posting.py` (`PostingSalaryComparison.median` và `compared_vnd_month`, kiểm hợp lệ, `_market_stats`; `HighReqLowPayFact.compared_vnd_month`), `haido_api/posting_match.py` (`posting_salary_value` một giá trị so sánh bằng Decimal thay `posting_salary_band`, `_position`, `_salary_part` dựng `median`, `compared_vnd_month` và `not_numeric` cho lương 0; `build_market(upto_factor=)`), `haido_api/posting_market_signs.py` (mức tin ghi và giá trị so của D3 qua `posting_salary_value`), `haido_api/posting_warnings.py` (D3 bắn theo giá trị so), `haido_api/stat_market.py` và `haido_api/fake_market.py` (truyền `upto_factor` của luật đã tiêm, `FakeMarket` giữ `self._rules`), `docs/api/openapi.json` (sinh lại), `docs/api/envelope-meta.md` (thêm `median`, `compared_vnd_month`, D3).
- Web: `web/lib/posting.ts` (kiểu và kiểm `median`, `compared_vnd_month`), `web/lib/posting-signals.ts` (nhãn D3), `web/lib/market-comparison-view.ts` (`payNote` riêng của Soi tin, "so ở mức", "trung vị", n tin ghi lương, "đến X"), `web/app/components/soi-tin/market-comparison.tsx` (ghi chú `data-pay-note`).
- Test: mới `tests/api/test_gh191_soi_tin_pay.py`, `web/tests/gh191-soi-tin-pay.test.tsx`; sửa `tests/api/posting_examples.py`, `tests/api/test_fr30_fr31_posting_ready_shapes.py`, `tests/api/test_gh387_gh389_posting_summary.py` (thêm `median`, `compared_vnd_month`), `tests/api/test_gh125_market_signs.py`, `tests/api/test_ad17_ordinal_allowlist.py`, `web/tests/gh125-market-comparison.test.tsx` (chữ detail của lương); fixture `web/tests/fixtures/posting-check-*.json` sinh lại bằng cách AD-17 (response của API giả, ví dụ `ready` từ `posting_examples.py`).
