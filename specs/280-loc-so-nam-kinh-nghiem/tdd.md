# TDD: Lọc bản đồ theo số năm kinh nghiệm (#280)

## Lệnh test

```bash
export HAIDO_TEST_DATABASE_URL=postgresql+psycopg://haido:haido_local@127.0.0.1:5433/haido_test
uv run pytest tests/core/test_ad10_rules_config.py tests/domain/test_fr33_aggregate_years.py \
  tests/steps/test_ad4_ingest.py tests/steps/test_fr33_aggregate_years_step.py \
  tests/api/test_fr33_city_shares_years.py tests/deploy/test_gh280_bo_loc_so_nam_khop_config.py -q
npx vitest run   # trong web/
```

## Danh sách hành vi

1. `years_options` đọc từ config `[0, 1, 2, 3, 5]`; thiếu hay sai (rỗng, âm, trùng, không tăng, không nguyên, bool, không phải mảng) thì `ConfigError` nêu `years_options`; `config_version` tăng.
2. Mốc `N` đếm cụm có `years_min ≤ N`; mốc `0` chỉ đếm tin không cần kinh nghiệm.
3. `any` ra đúng số như trước khi có bộ lọc; không truyền `years_options` thì chỉ có `any`.
4. Tin không ghi số năm chỉ nằm trong `any`.
5. `years_unstated` của ô là số cụm của (vai trò, cấp, phạm vi) không ghi số năm, giống nhau ở mọi mốc.
6. Cấp và số năm lọc cùng nhau; `seniority_mix` theo tập đã lọc.
7. Mỗi (vai trò, cấp, số năm) có đủ năm dòng, tổng bằng 1; n = 0 rơi vào `unknown`; cửa sổ 60 ngày giữ nguyên; thứ tự đầu vào không đổi kết quả.
8. Ingest chép `years_experience_min` vào `job_posting_facts.years_min`; đổi số năm thì có phiên bản dữ kiện mới.
9. Bước `aggregate` ghi đủ hàng theo `years`, số và `years_unstated` khớp đếm tay.
10. API: không gửi `years` như `any`; mốc trả `data.years`, mã ô `.y<N>`, cả cấp và số năm; giá trị lạ 422 nêu `years`; OpenAPI liệt kê enum, mặc định `any`.
11. API: `years_unstated` theo (vai trò, cấp), `null` ở `any`.
12. API: mẫu nhỏ theo ô của mốc; mốc không có tin là 404 kèm ngày; snapshot mới chưa có hàng mốc thì lùi về snapshot có; không có snapshot nào thì 404 không ngày, thông báo nói "bộ lọc".
13. Route chuyển `years` cho nguồn, mặc định `any`; bản giả có `all/entry/y1`.
14. Web: `YEARS_OPTIONS` = `any` + `years_options`, nhãn tiếng Việt, mặc định `any`.
15. Web: mở ở `years=any`; sáu nút đúng thứ tự, 44px, `aria-pressed`; bấm mốc gửi `years`; giữ cấp và vai trò; dòng tin bị bỏ chỉ khi khác `any`; khung chú thích có "Bộ lọc"; tiêu đề nêu số năm; response muộn bị bỏ; bộ chọn có ở cả hai lối xem.
16. Web: `data.years` lệch hoặc `years_unstated` không phải số đếm khi khác `any` thì không đọc được; view có `yearsLabel`, `unstatedNote`, `caption.filters`.

## RED (2026-11-12)

Chạy thật trên Postgres local (`haido_test`, cổng 5433), code chưa đổi.

- `uv run pytest <6 file> -q` → 3 lỗi collection:
  - `tests/domain/test_fr33_aggregate_years.py`: `TypeError: CountedPosting.__init__() takes 6 positional arguments but 7 were given` (chưa có `years_min`).
  - `tests/api/test_fr33_city_shares_years.py`: `AttributeError: 'RulesConfig' object has no attribute 'years_options'`.
  - `tests/deploy/test_gh280_bo_loc_so_nam_khop_config.py`: `ImportError: cannot import name 'YEARS_CODES'`.
- Ba file còn lại (`test_ad10_rules_config.py`, `test_ad4_ingest.py`, `test_fr33_aggregate_years_step.py`) → **17 failed, 119 passed**: 12 test config (chưa có khóa `years_options`), 2 test ingest (`SourceFactsRow` không nhận số năm, bảng chưa có `years_min`), 3 test bước aggregate (chưa có cột `years`). 119 test cũ vẫn xanh, kể cả khi `BASE` của test config có thêm dòng `years_options`.
- `npx vitest run` (web) → **11 failed, 149 passed**: cả 11 test của `fr33-years-filter.test.tsx` đỏ vì chưa có `DEFAULT_YEARS`/`YEARS_OPTIONS`, chưa có nhóm "Số năm kinh nghiệm", web chưa gửi `years` (helper không có reply cho URL thiếu `years`), client chưa kiểm `data.years`, view chưa có `yearsLabel`. 149 test cũ xanh với helper mới (echo `data.years`) và `buildEnvelope` mới.

## GREEN (2026-11-12)

Thứ tự sửa: config → bảng và migration 0006 → ingest → hàm tổng hợp → bước aggregate → API → web. Chạy lại đúng file test sau mỗi bước.

**Đổi thiết kế trong lúc GREEN.** Bản đầu trả `data.years_unstated: int`. Test `test_fr33_ban_gia_co_moc_1_cho_all_entry_va_so_tin_bi_bo` và 5 test API khác ra 500 `invalid_response`: `Envelope` (AD-17) từ chối "data.years_unstated là số đứng riêng ngoài Stat". Đổi sang `data.years_unstated_cell_id` trỏ tới ô `vn.<role>[.<level>].ynone` trong `meta.cells` (cùng mẫu `total_cell_id`); sửa test API, test web, `envelopes.ts`, helper `fetch.ts` theo tên mới và thêm test `test_fr33_so_tin_bi_bo_nam_trong_meta_cells_khong_la_so_tran_trong_data`. Hành vi người dùng thấy và AC không đổi. Spec, plan, data-model đã ghi lại.

**Test cũ phải sửa vì thêm chiều số năm** (không AC nào đổi):

- `test_dat20_aggregate_step.py`, `test_fr33_aggregate_level_step.py` (#93, #163): helper đọc `stat_*` theo (vai trò, cấp, phạm vi) nay gặp 6 hàng → thêm `years = 'any'`; số hàng nhân `1 + len(years_options)`; `ORDER BY` thêm `years`.
- `test_dat20_cli.py`: `594 ô`/`495 tỷ trọng` → `3564`/`2970`.
- `test_dat20_stat_tables.py`, `test_fr33_stat_city_shares_level.py`: head là 0006; cột và khóa có `years`, `years_unstated`; câu `INSERT` nêu `years`, `years_unstated` (hai cột không có giá trị mặc định).
- `test_dat20_stat_market.py`, `test_fr33_city_shares_level.py`: seed nêu `years = 'any'`; test double `city_shares` nhận `years`.
- `test_ad17_routes.py`: test double nhận `years`; khóa fixture `entry.y1` tách thành `level=entry&years=1`.
- `test_gh163_bo_loc_cap_bac_khop_config.py`: bản giả có thêm khóa `entry.y1`, chỉ so các khóa cấp.
- `test_ad4_snapshot_schema.py`: `job_posting_facts` có thêm `years_min` (số, không phải văn bản JD).
- Web `fr33-level-filter.test.tsx`, `fr33-map-screen.test.tsx`: URL có `&years=any`; thứ tự Tab có thêm sáu nút số năm giữa nút cấp bậc và dòng thành phố.
- Sinh lại `docs/api/openapi.json` (`HAIDO_UPDATE_OPENAPI=1`) và sáu fixture `web/tests/fixtures/city-shares-*.json` từ API giả.

**Test thêm sau code, không có RED riêng:** `tests/db/test_fr33_stat_years.py` (5 test của migration 0006) viết sau khi migration đã có, nên không chạy đỏ trước. Hành vi của migration đã được các test bước aggregate và ingest (đỏ ở RED vì thiếu cột) che một phần; file này thêm kiểm khóa chính, không có giá trị mặc định và hạ cấp.

| Lệnh | Kết quả |
|---|---|
| `uv run pytest <6 file của danh sách hành vi> -q` | xanh |
| `uv run pytest tests/db/test_fr33_stat_years.py -q` | 5 passed |
| `uv run pytest -q` (Postgres local) | **770 passed** |
| `PYTHONHASHSEED=0 uv run pytest -q -m determinism` | 6 passed |
| `PYTHONHASHSEED=1 uv run pytest -q -m determinism` | 6 passed |
| `uv run ruff check .` | All checks passed |
| `uv run python tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7` | 8 pass, 2 skip (FR-22, FR-24, có hạn), 0 fail |
| `uv run alembic heads` | `0006_haido_years_filter (head)` |
| `npx vitest run` (trong `web/`) | **160 passed** |
| `npm run lint` | sạch |
| `npx tsc --noEmit` | sạch |
| `npm run build` | thành công |

Đo cỡ thật: `aggregate_city_shares` với 6500 tin giả, cấu hình thật → 0,96 giây và 3564 ô (trước: 0,28 giây, 594 ô), bộ nhớ đỉnh khoảng 2 MB (`tracemalloc`). Giới hạn 512 MB của container kho không bị đe dọa.

## REFACTOR

Tách thân đếm cũ thành `_count_subset` (không đổi logic), `aggregate_city_shares` chỉ còn kiểm đầu vào, lọc tập con theo mốc và gắn `years_unstated`. Không đổi `CellKey`, không đổi `REGISTRY.md`.

## Đợt 2026-11-13 — #283 giải số năm ở bước ingest

Lý do: #283 sửa `haido_core/db/scraper_source.py` (đọc thêm mô tả, `read_facts`), `haido_core/steps/ingest.py` (phân loại lúc
ingest, làm mới nhãn của tin trong cửa sổ), `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py` (năm cột nhãn,
migration 0007). `years_min` nay là số đã giải: số tháng của nguồn → giá trị bước trích → luật đọc mục yêu cầu; "không yêu
cầu kinh nghiệm" → 0. Tin trong cửa sổ có dữ kiện cũ được làm mới tại S, nên tỷ lệ "không ghi số năm" giảm ngay ở lượt đêm
đầu sau deploy thay vì giảm dần trong 60 ngày. AC của #280 không đổi.

- RED: test của #280 không đổi kỳ vọng ngoài `test_fr33_migration_0006_noi_tiep_0005_va_la_head_duy_nhat` (head nay là 0007).
- GREEN: `tests/steps/test_ad4_ingest.py`, `tests/steps/test_fr33_aggregate_years_step.py`, `tests/db/test_fr33_stat_years.py`
  xanh; `uv run pytest -q` → 887 passed.

## Đợt 2026-11-13 — #284 thêm bảy vai trò

Lý do: số ô và tỷ trọng mỗi snapshot theo số vai trò: 18 × 6 × 9 × 6 = 5832 ô, 18 × 5 × 9 × 6 = 4860 tỷ trọng (trước 3564 và 2970). Bộ lọc số năm không đổi.

- RED: `tests/test_dat20_cli.py` và `test_dat20_determinism_hai_lan_aggregate_ra_cung_hang` đỏ vì số hàng.
- GREEN: đổi số hàng mong đợi; `uv run pytest -q` → 908 passed.

## Đợt 2026-11-13 — #285 34 tỉnh, Remote, Nước ngoài

Lý do: #285 đổi mã nơi (ô theo mốc số năm chỉ có ở nơi có tin; `years_unstated` của nơi không có ô 'không ghi số năm' là 0). Không AC nào của issue này đổi.

- RED: test đếm hàng theo mốc số năm, test head 0006 đỏ; lỗi `KeyError` khi tỉnh chỉ có tin ghi số năm (đã có test riêng ở #285).
- GREEN: sửa kỳ vọng theo mã nơi mới; `uv run pytest -q` → 947 passed; `npx vitest run` → 166 passed.

## Đợt 2026-11-12 — #145, #146 thêm phép đọc người mới vào `stat_market.py`

Lý do: #145, #146 thêm `StatMarket.newcomer_roles`, `_national_cells`, `_cell_meta` và hằng `ENTRY` vào `haido_api/stat_market.py`. `city_shares` và các hàm `_latest_readable`, `_shares`, `_cells`, `_sources` không đổi; `newcomer_roles` dùng lại `_latest_readable(conn, "entry")`.

- RED: không test nào của issue này đổi kỳ vọng.
- GREEN: `tests/api/test_dat20_stat_market.py`, `tests/api/test_fr33_city_shares_level.py`, `tests/api/test_fr33_city_shares_years.py` xanh trong lượt `uv run pytest -q` (Postgres) → 959 passed.

## Đợt 2026-11-12 — #147 export hàm kiểm hợp đồng của `web/lib/city-shares.ts`

Lý do: #147 thêm `export` cho `isRecord`, `isNonEmptyString`, `isStringArray`, `isCount`, `readErrorBody`, `isMeta` để màn người mới dùng chung luật đọc envelope. Thân hàm không đổi; `fetchCityShares` không đổi.

- RED: không test nào của issue này đổi kỳ vọng.
- GREEN: các test `fr33-*` và `ad17-city-shares-client` xanh trong lượt `npx vitest run` → 189 passed; `npx tsc --noEmit` sạch.

## Đợt 2026-11-13 — T020: lượt đêm đầu tiên trên production

Lý do: kiểm T020 sau deploy. Không đổi code, chỉ ghi kết quả chạy thật trên VPS (`ssh haidoit`).

- Log `/opt/haidoit/logs/daily-2026-11-13.log`, bước kho bắt đầu lúc 02:28:06 (+07:00) với image `sha-f0de523269d550a7b7c9973c7e4e1583a265a17d` (merge của PR #290):
  - `alembic upgrade head`: không lỗi.
  - Ingest snapshot 2026-11-13: 7 lượt chạy, 2566 tin, 2566 quan sát, 71 dữ kiện mới.
  - Lifecycle: 6534 tin (`config_version 2026-11-13.3`).
  - Aggregate: 8180 ô, 7208 tỷ trọng thành phố.
  - Publish: `Đã chốt snapshot 2026-11-13 (partial); nguồn lỗi: topdev.`
  - Không có traceback hay dòng lỗi nào của bước kho. Cả lượt kết thúc lúc 02:33:17.
- Snapshot 2026-11-13 được chốt ở trạng thái `partial`, không phải `published`: lúc lấy danh sách, TopDev bị ngắt kết nối (`ConnectionResetError(104)`, `listed=132 complete=False`). `partial` là trạng thái đọc được của API (`READABLE = ("published", "partial")`), và `meta.sources_failed` báo `topdev`.
- Lệnh `curl http://127.0.0.1:8000/api/v1/city-shares?role=all&level=entry&years=1` chạy trong VPS trả HTTP 200:
  - `meta.snapshot_date = 2026-11-13`, `snapshot_status = partial`, `sources_failed = ["topdev"]`.
  - `data.years = "1"`, `data.level = "entry"`, `data.role = "all"`.
  - `data.years_unstated_cell_id = "vn.all.entry.ynone"`, có trong `meta.cells`, `n = 143`.
  - `data.total_cell_id = "vn.all.entry.y1"`, `n = 550`; 22 dòng nơi.
- Kết quả: T020 đạt.

## Đợt 2026-11-13 — #293 bộ chọn số năm thành `<select>`

Lý do: #293 đổi hàng nút `aria-pressed` thành `<select>` có nhãn. Không AC nào của #280 đổi (bộ lọc chạy cùng bộ lọc cấp, màn nêu cả hai và ngày snapshot, mẫu nhỏ mờ như cũ, dùng được ở lối danh sách trên điện thoại).

- RED: `web/tests/fr33-years-filter.test.tsx` 8/11 đỏ (`Unable to find an accessible element with the role "combobox" and name "Số năm kinh nghiệm"`).
- GREEN: `fr33-years-filter` 11/11 xanh; `npx vitest run` → 197 passed. Đo trình duyệt thật ở `specs/293-bo-loc-dropdown/tdd.md`: ở 360px không cuộn ngang, ô cao 44px.

## Đợt 2026-11-13 (#148)

Lý do: `haido_api/stat_market.py` thêm bảo vệ entry > n cho `newcomer_roles`; phần `city_shares` không đổi.

- RED: không có, không test nào đổi kỳ vọng.
- GREEN: `uv run pytest tests/api/test_fr33_city_shares_years.py tests/api/test_dat20_stat_market.py -q` → 45 passed; `cd web && npx vitest run tests/fr33-years-filter.test.tsx` → 11 passed.

## Đợt 2026-11-15 — gộp main vào #212 (thêm nguồn `learning_path`)

Lý do: nhánh #212 thêm khóa `"learning_path"` vào hai lời gọi `create_app` của `tests/api/test_fr33_city_shares_years.py` (`create_app` đòi mọi nguồn) và đưa `pandas`, `spark`, `airflow` trở lại trong `skill_rates` của `fake_market.json`.

- RED: không có. Hành vi của issue không đổi; test chỉ thêm nguồn `learning_path` vào lời dựng `create_app` (nếu có) hoặc chạy lại trên fixture mới.
- GREEN (chạy lại thật, 2026-11-15): `uv run pytest -q tests/api/test_fr33_city_shares_years.py tests/api/test_ad17_web_fixtures.py` → 34 passed; toàn bộ `uv run pytest -q` → 1113 passed.

## Đợt 2026-11-16 (#111): file dùng chung đổi, hành vi của issue này không đổi

Lý do: nhánh `gh-111-ho-so-ky-nang` sửa file mà issue này từng đụng: `haido_api/fixtures/fake_market.json` (thêm `skill_rates` cho mọi vai trò, #149), `haido_api/schemas/market.py`, `routes/market.py`, `market_source.py`, `fake_market.py`, `stat_market.py` (chữ ký `skill_rates` nhận `have`, #149), `haido_api/main.py` và `tests/api/test_ad17_routes.py` (route `role-for-title`, #150), `docs/api/*`. Các thay đổi chỉ chạm `skill-rates` và route mới; `city-shares`, `newcomer-roles`, `skills` và khóa trình duyệt không đổi.

- RED: không có, vì không có hành vi nào của issue này đổi.
- GREEN: `uv run pytest -q` → 1018 passed, 217 skipped; `cd web && npx vitest run` → 21 files, 281 passed; `tools/gates/check_gates.py` → 8 pass, 2 skip, 0 fail.

## Đợt 2026-11-16 (theo #101)

Lý do: #101 sửa `haido_core/domain/population.py` (cửa sổ và việc khớp ô tách thành `postings_in_window`, `matches_cell` dùng chung; `_matches` đổi tên; kết quả đếm không đổi), `haido_core/steps/ingest.py` (ghi `vocab_version`), `haido_core/steps/aggregate.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`. `tests/db/test_fr33_stat_years.py` đổi kỳ vọng head Alembic từ 0008 sang 0009. Không thêm hành vi mới nào của issue này, không AC nào đổi.

Chạy lại thật sau thay đổi (đợt 2 của #101): `uv run pytest tests/domain/test_fr33_aggregate_years.py tests/steps/test_fr33_aggregate_years_step.py tests/db/test_fr33_stat_years.py tests/domain/test_dat20_population.py -q` → **30 passed**. Toàn bộ `uv run pytest -q` → **1194 passed**.

## Đợt 2026-11-17 (#166): file dùng chung đổi, hành vi của issue này không đổi

Lý do: #166 (hình response `skill-roles`) sửa file mà issue này từng đụng: `haido_api/market_source.py`, `fake_market.py`, `stat_market.py`, `routes/market.py`, `schemas/market.py`, `fixtures/fake_market.json`, `docs/api/*`, `tests/api/test_fr33_city_shares_years.py` (lời dựng `create_app`). Thay đổi: tham số `years` của `city-shares` không đổi.

- RED: không có, vì không có hành vi nào của issue này đổi; không test nào của issue này đổi kỳ vọng. RED của #166 nằm ở `specs/166-hinh-ky-nang-theo-vai-tro/tdd.md`.
- GREEN (chạy thật, 2026-11-17): `uv run pytest -q` (Postgres thật, DB `t166_test`) → 1510 passed, không skip; `cd web && npx vitest run` → 22 files, 293 passed; `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24` → 10 pass, 0 skip, 0 fail.

## Đợt 2026-11-17 (#166, đợt 2 theo review): file dùng chung đổi lần nữa, AC của issue này không đổi

Lý do: #166 đợt 2 (cỡ mẫu `skill_count` của `skill_rate`, `mentioned` theo mọi cấp, `data.level`, prod chọn nguồn `stat`) sửa thêm `haido_api/fake_market.py`, `fixtures/fake_market.json`, `schemas/market.py`, `routes/market.py`. Mốc số năm của `city-shares` không đổi.

- RED: không có, vì không có hành vi nào của issue này đổi. RED của #166 đợt 2 nằm ở `specs/166-hinh-ky-nang-theo-vai-tro/tdd.md`.
- GREEN (chạy thật, 2026-11-17): `uv run pytest -q` (Postgres thật, DB `fx166_test`, không skip) → 1538 passed; `cd web && npx vitest run` → 22 files, 298 passed; `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24` → 10 pass, 0 skip, 0 fail.

## Chạy lại (2026-11-17, #302)

#302 sửa `config/rules.toml` (`[sources].auto` thêm `topcv`, `config_version` lên `2026-11-17.1`), `tests/core/test_ad10_rules_config.py` và `tests/steps/test_ad4_ingest.py` (ví dụ nguồn chạy tay đổi từ `topcv` sang `linkedin`). Không đổi scenario của issue này.

- `uv run pytest -q` → 1018 passed, 217 skipped.

## Đợt 2026-11-17 (#151, #106, #103): file dùng chung đổi, AC của issue này không đổi

Lý do: tỷ lệ kỹ năng thật (#151), phép 2 `select_cell` (#106) và ràng buộc lớp đọc (#103) sửa file mà issue này từng đụng:

  - `haido_api/stat_market.py` (thêm `skill_rates` thật, đọc `stat_skill_rates`);
  - `docs/api/envelope-meta.md` (mô tả bản thật của `skill-rates`);

Hành vi và AC của issue này không đổi: thay đổi chỉ thêm (phương thức `skill_rates` thật, trường `order` có mặc định, một biến môi trường ở prod, một đoạn tài liệu); `city_shares`, `newcomer_roles`, `learning_path`, `skill_roles` của `StatMarket` giữ nguyên. Chi tiết: `specs/151-ty-le-ky-nang-that/plan.md`.

- RED: không có, vì không có hành vi nào của issue này đổi; không test nào của issue này đổi kỳ vọng. RED của #151, #106, #103 nằm ở `specs/151-ty-le-ky-nang-that/tdd.md`, `specs/106-chon-o-quay-ve/tdd.md`, `specs/103-api-doc-ty-le-that/tdd.md`.
- GREEN (chạy thật, 2026-11-17): `uv run pytest -q` (Postgres thật, DB `fx151_test`, không skip) → 1580 passed; `cd web && npx vitest run` → 298 passed; `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24` → 10 pass, 0 skip, 0 fail.

Cập nhật sau review (đợt 2, 2026-11-17): trong `StatMarket` chỉ `skill_rates` đổi thêm (404 khi ô không có hàng tỷ lệ, `n_scanned` nhất quán, chữ nhãn); hành vi và AC của issue này vẫn không đổi. RED và GREEN: `specs/151-ty-le-ky-nang-that/tdd.md` đợt 2.

## Đợt 2026-11-17 (#314): màn Bản đồ có lối 3D

Lý do: #314 sửa `web/app/components/map/map-screen.tsx` (lối 3D mặc định trên màn rộng có WebGL) và `view-switch.tsx` (nút 3D bật được). Bộ lọc vai trò, cấp bậc, số năm và cách gọi `city-shares` không đổi; lối 3D dựng từ cùng `buildCitySharesView`. Không AC nào của issue này đổi.

- RED: không có test nào của issue này đỏ.
- GREEN: `npx vitest run` → 27 files, 342 passed (jsdom không có WebGL nên các test cũ vẫn chạy ở lối 2D).

## Đợt 2026-11-17 (#316): màn Bản đồ có panel bên phải và lối 3D CSS

Lý do: #316 sửa `web/app/components/map/map-screen.tsx`: bố cục hai cột (panel "Tin <vai trò> nằm ở đâu" và "Nguồn và lưu ý" bên phải), lối 3D dựng bằng CSS 3D. Bộ lọc và cách gọi `city-shares` không đổi. Không AC nào của issue này đổi.

- GREEN: `npx vitest run` → 27 files, 347 passed.

## Đợt #168 (2026-11-17): file dùng chung đổi, AC của issue này không đổi

Lý do: #168 cài `StatMarket.skill_roles` đọc `stat_skill_rates` (số thật cho `skill-roles`), sửa file mà issue này từng đụng: `docs/api/envelope-meta.md`, `haido_api/stat_market.py`.
Hành vi và AC của issue này không đổi; thay đổi chỉ thêm phương thức `skill_roles` thật và chữ mô tả. RED, GREEN và mutation: `specs/168-ky-nang-vai-tro-that/tdd.md`.

## Đợt #324 (2026-11-19): câu chữ trên màn viết lại

Lý do: #324 viết lại chữ hiển thị bằng tiếng Việt dễ hiểu (bỏ nhãn `n = `, "snapshot", "entry-level"; câu thiếu mẫu "Mới có X tin, cần ít nhất 30"; khung nguồn "Đang xem", "Cập nhật", tên nguồn). File của issue này bị đụng: `web/lib/city-shares-view.ts`, `web/app/components/map/snapshot-caption.tsx`. Số, thứ tự và ẩn số theo ngưỡng không đổi. Câu trong scenario của `spec.md` đã sửa theo câu mới; ý của AC giữ nguyên (người dùng đồng ý 2026-11-19).

- RED và GREEN: `specs/324-cau-chu-de-hieu/tdd.md` (RED 42 failed / 299 passed; GREEN 357 passed, chạy `npx vitest run` từ PowerShell).

## Đợt #102 (2026-11-19): θ có phiên bản, AC của issue này không đổi

Lý do: #102 đóng băng θ (`config/theta.toml`, `theta-1` = 0,3/0,1), thêm `snapshots.theta_version` (migration 0010) và `meta.thresholds.theta_version`, sửa file mà issue này từng đụng: `config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fixtures/fake_market.json`, `haido_api/stat_market.py`, `haido_core/config.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/steps/aggregate.py`, `tests/api/test_dat20_stat_market.py`, `tests/api/test_fr33_city_shares_level.py`, `tests/core/test_ad10_rules_config.py`, `tests/db/test_ad4_snapshot_schema.py`, `tests/db/test_dat20_stat_tables.py`, `tests/db/test_fr33_stat_city_shares_level.py`, `tests/db/test_fr33_stat_years.py`, `web/lib/city-shares.ts`, `web/tsconfig.tsbuildinfo`.
Giá trị θ không đổi nên số, nhóm và hành vi của issue này không đổi; test chỉ thêm `theta_version` vào ngưỡng hoặc đổi head migration mong đợi sang 0010. Riêng `tests/core/test_ad10_rules_config.py`: `rules.toml` không còn `theta_core`/`theta_common` nên `BASE` dùng `theta_version`, và các ca kiểm θ cũ (thiếu khóa, giá trị ngoài [0, 1], `theta_common > theta_core`) đã chuyển sang `tests/core/test_gh102_theta_dong_bang.py`, nay kiểm trên `config/theta.toml`. RED, GREEN và đột biến: `specs/102-dong-bang-theta/tdd.md`.

## Đợt #327, #328 (2026-11-19): thêm route toàn cảnh thị trường, AC của issue này không đổi

Lý do: #327 và #328 thêm `GET /api/v1/market-overview` và sửa file mà issue này từng đụng (`haido_api/schemas/market.py`, `fake_market.py`, `market_source.py`, `routes/market.py`, `stat_market.py`, `fixtures/fake_market.json`, `docs/api/envelope-meta.md`, `tests/api/test_ad17_routes.py`). Thay đổi chỉ thêm: schema, phương thức, route, một mục fixture, một dòng `SAMPLE_QUERY`; route cũ và số của chúng không đổi.

- RED và GREEN: `specs/327-tong-quan-thi-truong-api/tdd.md`. `uv run pytest -q` → 1336 passed, 304 skipped.

## Đợt #217 (2026-11-25): lộ trình học thành chủ đề

Lý do: sửa file mà issue này từng đụng (trong số `fake_market.py`, `docs/api/openapi.json`, `docs/api/envelope-meta.md`, `tools/gates/check_gates.py`, `web/lib/learning-path.ts`, test lộ trình): chỉ phần lộ trình học. Hành vi và AC của issue này không đổi.

RED và GREEN: `specs/217-man-lo-trinh/tdd.md` đợt 4.

## Đợt #216 (2026-11-25): lộ trình thật trong StatMarket

Lý do: sửa file mà issue này từng đụng (trong số `stat_market.py`, `check_gates.py`, `envelope-meta.md`, `compose.prod.yml`, test lộ trình): chỉ phần lộ trình học. Hành vi và AC của issue này không đổi.

RED và GREEN: `specs/216-lo-trinh-that/tdd.md`.

## Đợt sửa 2026-11-27 (#230, hình tin dán "Soi tin")

**Vì sao sửa**: #230 thêm nguồn `posting_check` vào `SOURCE_ENV`, bảng `[posting_match]` vào `config/rules.toml`, ô `vn.backend.junior` vào
`fake_market.json`, route `posting-reads` và `posting-check`. Các file của issue này bị chạm: `config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/market_source.py`, `haido_api/routes/market.py`, `haido_api/stat_market.py`, `haido_core/config.py`, `tests/api/test_ad17_routes.py`, `tests/api/test_ad17_web_fixtures.py`, `tests/api/test_dat20_stat_market.py`, `tests/api/test_fr33_city_shares_level.py`, `tests/api/test_fr33_city_shares_years.py`, `tests/core/test_ad10_rules_config.py`.

**Hành vi của issue này**: không đổi; không AC nào của #280 đúng khác đi. Mọi thay đổi chỉ cộng thêm (khóa nguồn mới, mục cấu hình mới, ô và hàng
fixture mới, hàng tài liệu mới, nguồn `posting_check` trong các lời gọi `create_app` của test).

**RED/GREEN**: RED (chạy thật): trả 13 file test cũ dựng create_app với năm nguồn về bản ở HEAD rồi chạy với code mới thì 109 failed, 54 lỗi, 32 passed (thiếu nguồn posting_check). GREEN: sau khi thêm nguồn và sửa các file, uv run pytest -q toàn bộ được 2029 passed (không còn test nào đỏ của issue này). Chi tiết ở specs/230-hinh-soi-tin/tdd.md.

## Đợt 2026-12-01 (#164)

Sửa code dùng chung theo #164 (kiểu làm việc: `job_posting_facts.work_model`, bốn số `remote_n`, `hybrid_n`, `onsite_n`, `unstated_n` của `stat_cells`, migration 0011; `classify_version` và `config_version` của `rules.toml` cùng tăng như #283 FR-005). Hành vi của issue này không đổi, không AC nào đổi. Test "head duy nhất" và test cột của các file liên quan được cập nhật sang 0011 và cột mới. RED/GREEN của đợt này ở `specs/164-kieu-lam-viec/tdd.md`; toàn bộ test cũ của issue này vẫn xanh trong lần chạy toàn bộ cuối đợt.

## Đợt 2026-12-03 (#180, #181): thêm nguồn `city_detail`

Hành vi của issue này không đổi và các AC vẫn đúng. Các file chung bị sửa thêm cho route `city-detail` (xem `specs/180-chi-tiet-thanh-pho/`): `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/market_source.py`, `haido_api/routes/market.py`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `tests/api/test_ad17_routes.py`, `tests/api/test_ad17_web_fixtures.py`, `tests/api/test_dat20_stat_market.py`, `tests/api/test_fr33_city_shares_level.py`, `tests/api/test_fr33_city_shares_years.py`, `web/lib/city-shares.ts`. Kiểm lại bằng `uv run pytest -q` sau đợt review 2026-12-03: 2532 passed (chạy toàn bộ, kết quả ở `specs/180-chi-tiet-thanh-pho/tdd.md`), `ruff check .` sạch.

## Đợt 2026-12-04 (#182): nút mở chi tiết thành phố

Lý do: #182 sửa web/app/components/map/map-screen.tsx, share-bars.tsx, share-table.tsx, city-shares-view.ts để thêm nút "Xem chi tiết" và panel chi tiết thành phố. Hành vi của bộ lọc số năm và cách gọi `city-shares` không đổi; không AC nào của issue này đổi.

- GREEN: `cd web && npx vitest run` → 46 file, 594 passed (không RED mới: không có hành vi cũ nào đổi).

## Đợt (2026-12-04): gọn gốc repo của #369

Lý do: `tools/gates/check_gates.py`: gate AD-1 bỏ hai luật về `haido_pipeline` (package rỗng đã xóa); bỏ `_bmad-output` khỏi danh sách thư mục bỏ qua của AD-2. Luật cho `haido_core`, `haido_api`, `web` không đổi. Không đổi hành vi hay AC của issue này.

- GREEN: `uv run pytest -q` → 1937 passed, 369 skipped; `tools/gates/check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt #371 (2026-12-05)

Lý do: #371 (DEC-14) bỏ bước giảng viên rà soát nội dung lộ trình và sửa các file chung với issue này. Hành vi và AC của issue này không đổi. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt #234 (2026-12-05)

Lý do: `StatMarket.posting_check` có số thật; sửa chú thích và mô tả 503 ở file chung (`haido_api/stat_market.py`, `routes/market.py`, `market_source.py`, compose) và cổng FR-22. Hành vi và AC của issue này không đổi, nên không có RED mới. Toàn bộ test cũ vẫn xanh (kết quả ở `specs/234-soi-tin-that/tdd.md`).

## Đợt 2026-12-07 (#115, review fixes)

Lý do sửa: #115 sửa file mà issue này từng đụng: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/fake_market.py` (thêm `language_shares` cho bản giả); `haido_api/fixtures/fake_market.json` (thêm khối `language_shares`); `haido_api/market_source.py` (thêm phương thức `language_shares` vào giao diện); `haido_api/routes/market.py` (thêm route `/language-shares`); `haido_api/schemas/market.py` (thêm schema ngoại ngữ); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`); `haido_core/config.py` (đọc mục `[languages]` vào `ClassifyConfig`); `haido_core/db/snapshot_store.py` (ghi và đọc `stat_language_shares`, đọc cột `languages`); `haido_core/db/tables.py` (thêm cột `job_posting_facts.languages` và bảng `stat_language_shares`); `haido_core/domain/population.py` (`CountedPosting` có thêm trường `languages`); `haido_core/steps/aggregate.py` (ghi `stat_language_shares`); `haido_core/steps/ingest.py` (lưu nhãn `languages` của tin); `web/lib/city-shares.ts` (thêm `language_share` vào `MeasureKind`). Hành vi và AC của issue này không đổi.

Test riêng của issue này (file do issue này thêm) đổi:

- `tests/db/test_fr33_stat_years.py`: head Alembic mong đợi thành `0012_haido_language_shares`; chạy bản cũ trên code mới: 1 đỏ (head là 0012).

RED: là các số đỏ ở trên, đo ngày 2026-12-07 bằng cách chạy bản test cũ (lấy từ HEAD) trên code mới; không test nào đỏ vì hành vi của issue này đổi. GREEN: bản test hiện hành xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`).

Test dùng chung mà issue này từng đụng và #115 đổi (RED/GREEN của chúng ghi ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`, không tính cho issue này): `tests/api/test_ad17_routes.py`; `tests/api/test_ad17_web_fixtures.py`; `tests/core/test_ad10_rules_config.py`; `tests/db/test_ad4_snapshot_schema.py`; `tests/db/test_dat20_stat_tables.py`; `tests/db/test_fr33_stat_city_shares_level.py`.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`check_gates`, `envelope-meta`, `fake_market.py`, `openapi.json`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-08 (#117)

Lý do sửa: #117 sửa file mà issue này từng đụng (file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `skill_pairs` và cập nhật `_note`); `haido_api/market_source.py` (thêm phương thức `skill_pairs` vào giao diện); `haido_api/routes/market.py` (thêm route `/skill-pairs`); `haido_api/schemas/market.py` (thêm schema `SkillPairsData`); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`); `haido_core/db/snapshot_store.py` (ghi `stat_skill_pairs` trong `replace_stats`); `haido_core/db/tables.py` (thêm bảng `stat_skill_pairs`); `haido_core/steps/aggregate.py` (gọi `aggregate_skill_pairs` và ghi `stat_skill_pairs`) | file test: `tests/api/test_ad17_routes.py` (thêm `/api/v1/skill-pairs` vào danh sách route và mẫu cỡ riêng của `pair_share`); `tests/db/test_ad4_snapshot_schema.py` (thêm `stat_skill_pairs` vào tập bảng mong đợi); `tests/db/test_dat20_stat_tables.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_fr33_stat_city_shares_level.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_fr33_stat_years.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`)). Hành vi và AC của issue này không đổi. RED: bản test cũ (assert head Alembic `0016_merge_user_data_language`) chạy trên code có migration 0017: đỏ vì head là `0017_haido_skill_pairs`, đo ngày 2026-12-08 (3 test head của issue này hoặc dùng chung, xem `specs/117-ky-nang-di-cung/tdd.md`); không test nào đỏ vì hành vi của issue này đổi. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).


## Đợt 2026-12-08 (#117, web)

Lý do sửa: #117 sửa file web mà issue này từng đụng: `web/lib/city-shares.ts` (thêm `"pair_share"` vào `MeasureKind` (chỉ thêm)). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi, nên không có RED riêng; GREEN: `cd web && npx vitest run` xanh (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).


## Đợt 2026-12-08 (#117, fixture web)

Lý do sửa: #117 thêm bốn ca `skill-pairs` vào `tests/api/test_ad17_web_fixtures.py` (thêm bốn ca `skill-pairs` so fixture của web với response của API giả; các ca cũ không đổi). Hành vi và AC của issue này không đổi; các ca cũ của file vẫn xanh (`uv run pytest -q tests/api/test_ad17_web_fixtures.py`: 53 passed). RED của bốn ca mới: 4 failed khi chưa có file fixture khớp (ghi ở `specs/117-ky-nang-di-cung/tdd.md`).

## Đợt 2026-12-08 (#118)

Lý do sửa: #118 sửa file mà issue này từng đụng: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `level_ladder`); `haido_api/market_source.py` (thêm phương thức `level_ladder` vào giao diện); `haido_api/routes/market.py` (thêm route `/level-ladder`); `haido_api/schemas/market.py` (thêm schema `LevelLadderData` và `RISE_LIMIT`); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`); `tests/api/test_ad17_routes.py` (thêm `/api/v1/level-ladder` vào danh sách route và yêu cầu AD-17); `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `level-ladder`; các ca cũ không đổi). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`).

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json`, `haido_api/schemas/market.py` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.

## Đợt 2026-12-08 (#139 AC2)

Lý do: cổng FR-22 mở rộng sang tín hiệu và câu nhận định, `deferred.json` bỏ mục `FR-22`. Không đổi hành vi hay AC của issue này, nên không có RED mới. RED/GREEN: `specs/139-cong-tat-dinh-lo-trinh/tdd.md`, đợt 2026-12-08; `check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt 2026-12-08 (#125)

Lý do: #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `posting-check`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Không thêm test cho issue này. RED: không có (không đổi hành vi của issue này). GREEN: `uv run --frozen pytest -q tests` 2881 passed, 541 skipped (test Postgres bỏ qua vì không có DB); `check_gates.py` 10 pass.

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `config/rules.toml`, `docs/api/openapi.json`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_core/db/tables.py` (thêm bảng `stat_posting_distributions`); `haido_core/db/snapshot_store.py` (`replace_stats` nhận thêm `posting_distributions` (xóa, kiểm tổng, ghi cùng transaction)); `haido_core/steps/aggregate.py` (bước `aggregate` ghi thêm phân bố số năm và số kỹ năng của ô); `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)); `tests/db/test_ad4_snapshot_schema.py` (thêm bảng vào danh sách); `tests/db/test_dat20_stat_tables.py` (head Alembic 0017 → 0018); `tests/db/test_fr33_stat_city_shares_level.py` (head Alembic 0017 → 0018); `tests/db/test_fr33_stat_years.py` (head Alembic 0017 → 0018). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `haido_core/config.py`, `haido_core/db/scraper_source.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/population.py`, `haido_core/steps/aggregate.py`, `haido_core/steps/ingest.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).
