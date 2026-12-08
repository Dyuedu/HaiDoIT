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
