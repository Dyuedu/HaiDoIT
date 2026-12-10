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

- Đợt 2026-12-08 (#387, #388, #389): `summary.demand`/`summary.pay` (#389) đọc `market` (phân vị số năm, số kỹ năng; `salary.position`) ở máy chủ; hình `market` không đổi. Các test đổi `market` hợp lệ trong `test_fr30_fr31_posting_ready_shapes.py` bỏ `summary` trước khi kiểm.

## Đợt 2026-12-08: nguồn `stat` (bảng phân bố của bước tổng hợp)

**Lý do**: production trả `market.status = not_ready` vì chưa bảng `stat_*` nào giữ phân bố của ô (T014).

### Lệnh test

```bash
HAIDO_TEST_DATABASE_URL=postgresql+psycopg://postgres:pw@localhost:55433/haido_test uv run --frozen pytest -q \
  tests/domain/test_gh125_posting_distributions.py tests/db/test_gh125_stat_posting_distributions_table.py \
  tests/steps/test_gh125_posting_distributions_step.py tests/api/test_gh125_so_sanh_thi_truong_stat.py tests/api/test_gh125_market_signs.py
```

### Danh sách hành vi

1. Hàm thuần: phân bố số năm (số nhỏ nhất đã ghi của cụm) và số kỹ năng (hợp trong cụm, chỉ mã trong từ vựng) theo ô; tổng số kỹ năng bằng `n_scanned` của `skill_rates` ở mọi ô; chỉ ô toàn quốc, số năm `any`; bỏ tin ngoài cửa sổ; `n` lệch là `ValueError`; hàng thưa, thứ tự ổn định bất kể thứ tự đầu vào; chưa có hàng lương.
2. Migration 0018: một head nối 0017; cột đúng và khớp `tables.py`; CHECK thước đo, `value >= 0`, `n >= 1`; khóa ngoại tới `stat_cells`; hạ cấp bỏ bảng, nâng lại được.
3. Bước `aggregate` ghi bảng; chạy lại ra cùng hàng; `publish` giữ nguyên.
4. API `stat`: AC1 (phân vị, khoảng tin cậy, `n_by_measure`), AC2 (29 tin), AC3 (lương 0/30 và so P25–P75 khi có hàng), quay về ô mọi cấp, snapshot trước 0018 là `not_ready`, ô không có hàng là `not_enough_data`, tổng số kỹ năng lệch là 500, lương USD không tỷ giá là `not_ready` (không 500), D1/D3 đánh giá được, AD-7 (chỉ đọc `stat_*`), cùng query cùng số và dùng chung `build_market` với bản giả.
5. `market_sign_inputs`: P90/P75/P25 kiểu 7, dưới ngưỡng `null_data`, lương trần quy đổi như `market`; bản giả đánh giá D1 ở ô junior.

### RED (2026-12-08, chạy thật)

- Không Postgres: `pytest tests/domain/test_gh125_posting_distributions.py tests/api/test_gh125_market_signs.py` → **2 error khi collection** (`ModuleNotFoundError: haido_core.domain.posting_distributions`, `haido_api.posting_market_signs`). Đỏ vì module chưa có.
- Có Postgres: `pytest tests/db/test_gh125_stat_posting_distributions_table.py tests/steps/test_gh125_posting_distributions_step.py tests/api/test_gh125_so_sanh_thi_truong_stat.py` → **18 failed, 1 passed**. 4 test migration đỏ vì head vẫn là 0017 và bảng chưa có; 2 test bước đỏ vì bảng chưa có (`UndefinedTable`) và `AggregateResult` chưa có `posting_distributions`; 12 test API đỏ vì không ghi được hàng phân bố (bảng chưa có) và `market` vẫn `not_ready`. Test xanh duy nhất là "snapshot tính trước 0018 thì `not_ready`" (đúng với hành vi cũ).

### GREEN (2026-12-08)

- Năm file test của đợt: **24 passed** (domain 7, migration 4, bước 2) + **17 passed** (API `stat` 13, `market_sign_inputs` 4). Hai lỗi ở chính test đã sửa trước khi xanh: phân vị số kỹ năng tính tay sai (67, không phải 50) và ca "ô không có hàng" cần ô mọi cấp để phép 2 có chỗ quay về; `PostingSalary` cần đủ hai khóa `min`, `max`.
- Head Alembic trong 9 test `tests/db/` cũ đổi `0017` → `0018`; `test_ad4_snapshot_schema.py` thêm bảng.
- `tests/api tests/domain tests/db tests/steps` với Postgres: **2727 passed**; `tests/core tests/deploy tests/tools tests/*.py`: **752 passed**. Lần chạy cả bộ đầu tiên có 56 failed ở `test_fr30_fr31_posting_ready_shapes.py` và vài file khác lúc tác nhân khác đang ghi `haido_api/schemas/posting.py`; chạy lại riêng (99 passed) và chạy lại cả nhóm đều xanh.
- `ruff check .`: All checks passed. `check_gates.py`: 10 pass (AD-7, AD-25 gồm).
- Không đổi schema response, nên không sinh lại `docs/api/openapi.json`; `test_ad17_web_fixtures.py` vẫn xanh nên fixture web không lệch.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/posting_match.py`, `haido_api/stat_market.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/posting_distributions.py`, `haido_core/steps/aggregate.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi thay đổi nhưng AC không đổi: thước `salary` của `stat_posting_distributions` nay có hàng (lương đã giải ở `ingest`, #191), nên `market.salary` ở nguồn `stat` là `compared` khi ô có từ 30 cụm ghi lương, thay vì luôn "chưa đủ dữ liệu (0/30 tin ghi lương)"; dưới 30 vẫn như cũ. Các câu ở đợt 2026-12-08 nói "kho chưa lưu lương" chỉ đúng tới #191. Phân vị lương của `market.salary` nay gọi `salary_percentiles` (cùng số, cùng phép làm tròn). Test: `tests/steps/test_gh191_market_salary_end_to_end.py`, `tests/api/test_gh191_level_pay_builder.py` (so với `build_market`). Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: DEC-10 (#136) đã chốt; Soi tin thiếu trung vị, ghi chú "lương đăng tuyển, không phải lương thực nhận" và số tin ghi lương ở trạng thái đủ mẫu; tin dán "Tới X" so ở X trong khi mẫu thị trường góp 0,9X. Chi tiết RED/GREEN và số test ở `specs/191-luong-theo-cap/tdd.md` (đợt 2026-12-10).

Hành vi: (1) `market.salary.median` là P50 cùng hàm với `low`, `high`; (2) "Tới X" của tin dán so ở X x `upto_factor`, hệ số đọc từ cấu hình; (3) dòng lương in "trung vị" và "n tin ghi lương" khi đủ mẫu; (4) ghi chú lương luôn có khi `ready`; (5) không có trung bình.

RED: `tests/api/test_gh191_soi_tin_pay.py` **8 fail, 2 pass** (thiếu `median`, "Tới X" so nguyên X, `upto_factor` chưa là tham số, trần D3 chưa nhân 0,9); `web/tests/gh191-soi-tin-pay.test.tsx` **5 fail, 2 pass** (fixture chưa có `median`, chưa có `payNote`, bộ kiểm chưa đòi `median`).

## Đợt 2026-12-10, vòng sửa review (#191)

Lý do: người dùng quyết 2026-12-10 rằng tin dán rút về MỘT giá trị so sánh (trung điểm của khoảng, "Từ A" là A, "Tới X" và "0 - X" là X x `upto_factor`) và `market.salary.compared_vnd_month` đưa giá trị ấy; D3 bắn theo giá trị so, dữ kiện D3 thêm `compared_vnd_month`, nhãn D3 tách "Lương cao nhất tin ghi" và "Mức lương dùng để so". RED/GREEN và số test ở `specs/191-luong-theo-cap/tdd.md` (đợt 2026-12-10, vòng sửa review): API **1821 passed**, web **859 passed**. Kiểm AC của issue này trước khi sửa: không AC nào đổi.

## Đợt 2026-12-10 (#132)

File chung `web/lib/level-ladder-view.ts` và `web/app/components/level-ladder/level-ladder-screen.tsx` đổi câu dẫn (số tin sang ô số riêng, DEC-6); hành vi của issue này không đổi, test của issue này vẫn xanh (web 861 passed).
