# TDD: #125 So với tin tương tự

## Lệnh test

```bash
uv run --frozen pytest -q tests/domain/test_ad26_gh105_phan_vi.py tests/api/test_fr30_gh125_so_sanh_thi_truong.py
uv run --frozen pytest -q tests                      # cả bộ (không có HAIDO_TEST_DATABASE_URL: test Postgres bị bỏ qua)
uv run --frozen ruff check . && uv run --frozen python tools/gates/check_gates.py
cd web && npx vitest run tests/gh125-market-comparison.test.tsx && npx vitest run && npx tsc --noEmit -p .
```

## Danh sách hành vi

1. Phép 5: phân vị kiểu 7, hạng giữa, khoảng bootstrap tất định theo seed, đầu vào sai là `ValueError` (`test_ad2_phep5_*`, `test_ad26_*`).
2. AC1: từ 30 tin, số năm và số kỹ năng là phân vị; khoảng tin cậy khi n < 100, không có khi n từ 100.
3. AC2: dưới 30 tin, `not_enough_data` và `null_data`; X/30 lấy từ `meta` (API giả: số năm 24/30 ở ô junior).
4. AC3: lương so với P25–P75 khi từ 30 tin có lương (below / within / above); dưới 30 là `not_enough_data` kèm lương quy đổi; quy đổi USD và lương năm (AD-10).
5. AC4: không ghi lương là `not_stated` + `salary_not_stated`, dòng trung tính trên màn; có nói lương mà không số là `not_numeric`.
6. AC5: `ready` luôn có `comparisons_not_verdict`; màn hiện câu cố định khi có so sánh, không hiện khi `not_ready`.
7. AD-22: phân bố lệch `n_by_measure` là lỗi của nguồn; cùng query cùng số; `check_against_meta` không báo lỗi.
8. DEC-6, FR-25/31/47: câu ngoài ô bảng không có chữ số, không có từ cấm.

## RED (2026-12-08)

Chạy thật, trước khi có code:

- Đợt 1 (chưa có `haido_core/domain/percentiles.py`, chưa có `build_market`): `pytest tests/domain/test_ad26_gh105_phan_vi.py tests/api/test_fr30_gh125_so_sanh_thi_truong.py` → **2 error khi collection** (`ModuleNotFoundError: haido_core.domain.percentiles`; `ImportError: cannot import name 'MarketSample' from haido_api.posting_match`). Đỏ vì module chưa có, chưa chứng minh hành vi.
- Đợt 2 (đã có phép 5 và `build_market`, chưa nối vào `FakeMarket`): cùng lệnh → **3 failed, 21 passed**. Ba test qua API giả đỏ vì `data.market` vẫn `not_ready` (`market["cell_id"]` là `None`, `market["salary"]` là `None`). Đây là RED của hành vi "API trả so sánh".
- Web: `npx vitest run tests/gh125-market-comparison.test.tsx` → **1 file failed, no tests** (không resolve được `@/lib/market-comparison-view` và component). Đỏ vì module chưa có.

Sau khi nối bản giả, cả bộ `tests/api tests/domain tests/tools` đỏ **12 failed**: 7 fixture web `posting-check-*.json` lệch response (5 cũ đổi `market`, 2 ca mới chưa có file), 4 test cũ của #230 giả định bản giả luôn `not_ready` (`test_fr28_market_va_warnings_chua_xong_la_not_ready`, `test_ad22_su_kien_chua_doi_ket_qua_o_230`, hai test `test_fr30_market_not_ready_*`), 1 `test_ad2_cong_tren_repo_that` (chạy lại riêng thì xanh; đoán là đọc file đang được tác nhân khác ghi dở, không tái hiện được). Web: 3 test cũ của #230 đỏ vì cùng giả định.

## GREEN (2026-12-08)

- `tests/domain/test_ad26_gh105_phan_vi.py` + `tests/api/test_fr30_gh125_so_sanh_thi_truong.py`: **24 passed**.
- Sinh lại 5 fixture `web/tests/fixtures/posting-check-*.json`, thêm 2 (`backend.junior-market`, `backend.intern-market`); sửa 3 test Python và 2 test web của #230 (ghi ở spec/tdd của #230).
- `uv run --frozen pytest -q tests`: **2881 passed, 541 skipped** (bỏ qua là test cần Postgres; nguồn `stat` không đổi).
- `uv run --frozen ruff check .`: All checks passed. `check_gates.py`: 10 pass, 0 failed.
- `docs/api/openapi.json` sinh lại (`HAIDO_UPDATE_OPENAPI=1`, chỉ đổi mô tả của `PostingMarket`); `test_ad17_routes.py` 115 passed.
- Web: `tests/gh125-market-comparison.test.tsx` **7 passed**; cả bộ `npx vitest run` **63 files, 808 passed**; `tsc --noEmit` sạch; eslint sạch trên các file đã sửa. `web/tsconfig.tsbuildinfo` đã trả lại.

- Đợt 2026-12-08 (#124 AC4): ghép vào màn Soi tin; `warnings` của `posting-check` dựng bằng `posting_warnings.build_warnings` ở cả nguồn giả và `stat`; mục chờ "đang hoàn thiện" bỏ khỏi `posting-view.ts`. Xem `specs/124-soi-tin-chi-xem-so-sanh/`.
