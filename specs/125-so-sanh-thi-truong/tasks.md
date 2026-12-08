# Tasks: #125 So với tin tương tự

Task test đứng trước task code.

## #240 Số năm và số kỹ năng

- [x] T001 Test: `tests/domain/test_ad26_gh105_phan_vi.py`; `test_fr30_gh125_so_sanh_thi_truong.py` (AC1, AC2, not_stated, phân bố lệch)
- [x] T002 Code: `haido_core/domain/percentiles.py`, `haido_api/posting_match.py` (`build_market`, `_percentile_part`)
- [x] T003 Test: ca qua API giả (ô junior, ô quay về)
- [x] T004 Code: `haido_api/fake_market.py`, `haido_api/fixtures/fake_posting_market.json`

## #241 Lương

- [x] T005 Test: AC3 (đủ mẫu, dưới ngưỡng), AD-10 quy đổi, AC4 (không ghi lương, không có số)
- [x] T006 Code: `convert_salary`, `_salary_part` trong `posting_match.py`
- [ ] T007 Chờ #136 chốt quy tắc lương (hiện theo đề xuất DEC-10) và #104 (tỷ giá thật của snapshot)

## #242 Câu "không phải kết luận"

- [x] T008 Test: AC5 (API và web)
- [x] T009 Code: `note = comparisons_not_verdict` khi `ready`; `VERDICT_NOTE` trong `web/lib/market-comparison-view.ts`

## #243 Kiểm thử và màn

- [x] T010 Test web: `web/tests/gh125-market-comparison.test.tsx`
- [x] T011 Code web: `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`
- [x] T012 Sinh lại fixture web và `docs/api/openapi.json`; sửa test cũ giả định `not_ready`
- [ ] T013 Nối `MarketComparison` vào `soi-tin-screen.tsx` (người điều phối)
- [ ] T014 Nguồn `stat`: bảng phân bố của bước tổng hợp + đọc trong `StatMarket.posting_check` (việc DE, ngoài phạm vi đợt này)
