# TDD: Kỹ năng hay đi cùng nhau (#117)

## Lệnh test

```bash
export HAIDO_TEST_DATABASE_URL=postgresql+psycopg://<user>:<mật khẩu>@127.0.0.1:5433/haido_test   # cổng 5433, DB haido_test
uv run pytest -q tests/domain/test_gh117_skill_pairs_domain.py tests/db/test_gh117_skill_pairs_table.py \
  tests/steps/test_gh117_skill_pairs_steps.py tests/api/test_gh117_skill_pairs.py tests/api/test_gh117_skill_pairs_stat.py \
  tests/tools/test_gh117_ad7.py
```

Chạy riêng từng nhóm: `tests/api`, `tests/steps tests/db`, phần còn lại (`--ignore` ba nhóm trên); không chạy hai pytest cùng lúc vì dùng chung `haido_test`.

## Danh sách hành vi

1. Quy tắc hợp: hai tin của một cụm góp kỹ năng cho cùng một cụm; cụm đếm một lần cho một cặp (`test_ad5_gh117_quy_tac_hop_*`).
2. Mẫu số là cụm đã quét (cụm `None` không vào), bằng `n_scanned` của `skill_rates` ở cùng ô; chỉ mã trong từ vựng (`test_ad5_gh117_dem_cum_*`, `*_mau_so_bang_n_scanned_*`).
3. Cặp có `a < b` theo điểm mã (`ab_testing` trước `abap`); lưu thưa (`n_both >= 1`); chỉ nhóm `entry`; vai trò `all` không có hàng.
4. Vai trò có `n_scanned` dưới `min_sample` không có hàng; đúng 30 thì có; ngưỡng tính trên cụm đã quét, không trên `n` của ô (`test_ad17_gh117_*` ở domain).
5. `n` của ô lệch số cụm đếm lại thì `ValueError`.
6. Bảng `stat_skill_pairs`: cột, CHECK (thứ tự, thưa, `n_both <= n_scanned`), khóa chính, migration 0017 là head, hạ cấp và nâng lại.
7. `aggregate` ghi bảng trong cùng transaction, chạy lại ra cùng hàng, publish giữ nguyên.
8. API (giả và thật): thứ tự `count` giảm dần rồi mã; tối đa 10 cặp; lọc theo `skill` đặt kỹ năng đó đứng đầu và vẫn cắt 10; mã lạ 404 `unknown_skill`; vai trò lạ, `all`, mã sai khuôn 422; `not_enough_data` với `pairs = []`; `ok` rỗng; chưa có snapshot cặp 404 `unknown_cell`; snapshot `open` không đọc được; hàng hỏng `n_scanned > n` là 500.
9. AD-17: mọi `Stat` là `pair_share` cùng ô, `display` khớp `suppression_for` trên `skill_count`; `meta.cells[...].n_by_measure.skill_count = data.n`.
10. AD-7: API chỉ đọc `stat_*` (không đụng `job_*`), chỉ `stat_market.py` nhắc bảng, không `GROUP BY`/`COUNT`.
11. Web: xem mục "Web".

## RED (2026-12-08)

Chạy thật, code chưa có.

- Không cần Postgres, ba file: `tests/domain/test_gh117_skill_pairs.py` (khi đó chưa đổi tên), `tests/domain/test_ad17_display_policy.py`, `tests/api/test_gh117_skill_pairs.py`: **3 errors khi collection** (không có `haido_core.domain.skill_pairs`; không có `MeasureKind.PAIR_SHARE`; `KeyError: 'skill_pairs'` ở fixture).
- Có Postgres (`tests/db`, `tests/steps/test_gh117_skill_pairs_steps.py`, `tests/api/test_gh117_skill_pairs_stat.py`, `test_ad17_meta_nguon_stat.py`, `test_ad17_routes.py`, `tests/tools/test_gh117_ad7.py`): **34 failed, 202 passed**. Đỏ vì: bảng `stat_skill_pairs` chưa có (4 test của `test_gh117_skill_pairs_table.py`, 10 của `test_gh117_skill_pairs_stat.py`, 3 của steps, 2 của `test_gh117_ad7.py`), head Alembic vẫn là `0016_merge_user_data_language` (các test head đã sửa thành 0017 trong `tests/db`), route `/api/v1/skill-pairs` chưa có (3 test `test_ad17_meta_nguon_stat.py`, 4 test `test_ad17_routes.py` gồm 3 mục `skill-pairs`). Năm dòng đầu của danh sách đỏ lúc đó bị cắt khỏi đầu ra; đã đo lại thật ở "Đợt 2026-12-08 sửa review" (mục RED trung thực): đó là các test head Alembic ở `tests/db`.
- Sau khi có module và route (chưa sửa fixture khớp mọi nơi): `tests/api/test_gh117_skill_pairs.py` còn **1 failed** (route chấp nhận tham số lạ `level`; test sai quy ước, xem quyết định 10 của `spec.md`, đã bỏ assert đó) và **1 failed** (`c.code` trên dict, lỗi của test), `tests/tools/test_gh117_ad7.py` **1 failed** (docstring `market_source.py` nhắc tên bảng; đổi lời).
- Sau khi nối đủ: `tests/api/test_gh117_skill_pairs_stat.py::test_ad17_gh117_gioi_han_10_cap` đỏ vì test chèn cặp sai thứ tự mã (CHECK chặn), `tests/db/test_ad4_snapshot_schema.py` **2 failed** (thiếu `stat_skill_pairs` trong tập bảng), `test_ad17_openapi_da_commit_khop_voi_code` **1 failed** (cần sinh lại `docs/api/openapi.json`). Đã sửa cả ba.

## GREEN (2026-12-08)

- Nhóm riêng của #117: xanh (xem bốn dòng dưới).
- `tests/api`: **1543 passed**.
- `tests/steps tests/db`: **277 passed**.
- Phần còn lại (`tests` bỏ `api`, `steps`, `db`): lần đầu **1 failed, 1361 passed**: `tests/tools/test_gh342_loadtest_seed.py` đỏ vì CHECK `skill_a < skill_b` so theo locale của DB (`ab_testing` đứng sau `abap` trong Postgres, nhưng `sorted()` của Python cho `ab_testing` trước). Sửa: CHECK dùng `COLLATE "C"` (migration 0017, chưa phát hành), thêm ca `ab_testing`/`abap` vào `test_gh117_check_chan_hang_sai` và `test_ad5_gh117_thu_tu_a_b_la_thu_tu_diem_ma_khong_theo_locale`. Sau sửa: `tests/tools` **229 passed** cùng `tests/db/test_gh117_skill_pairs_table.py`.
- `uv run ruff check haido_api haido_core tests`: All checks passed.
- `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24`: 10 pass (lần đầu FR-25/31/47 đỏ vì chữ "tin giảm" trong docstring route khớp cụm cấm "tin giả"; đổi thành "số cụm giảm dần").
- GREEN cuối cùng sau mọi sửa: sau mọi sửa chạy lại `tests/api` (1543 passed, trước khi đổi CHECK sang `COLLATE "C"`; API không đọc CHECK), rồi `tests/steps tests/db tests/tools tests/domain`: 1175 passed, 1 failed (`test_gh164_work_model_steps.py::test_gh164_aggregate_bon_so_cong_bang_n_va_null_la_unstated`, chạy riêng 8 passed, không lặp lại; chạy lại cả `tests/steps`: 174 passed). Phần còn lại ngoài các nhóm trên (`tests/core`, `tests/deploy`, file gốc) xanh trong lần chạy phần còn lại (1361 passed, ngoài test loadtest đã sửa). Không test nào bị bỏ qua (skipped 0).

## Đợt sửa các issue cũ

Mã và test dùng chung của các issue cũ (100 đến 371) được sửa chỉ để thêm: danh sách ở `plan.md` của từng issue, kèm một mục "Đợt 2026-12-08 (#117)" ở `tdd.md` của từng issue. Phần web (đợt sửa review) thêm mục "Đợt 2026-12-08 (#117, web)" cho 22 issue có thư mục `specs/` (102, 103, 106, 115, 144, 147, 151, 152, 153, 154, 163, 170, 180, 181, 206, 207, 210, 211, 217, 280, 285, 324), và mục "(#117, fixture web)" cho 13 issue. Hai test cũ thật sự bị sửa assertion: `fr22-mo-lo-trinh-tu-ky-nang` (#153) và `fr18-fr19-us-a2-ac` (#154); AC của các issue cũ không đổi.

## Web

Lệnh test: `cd web && npx vitest run tests/gh117` (toàn bộ: `npx vitest run`).

## Danh sách hành vi
View (`tests/gh117-skill-pairs-view.test.ts`, 12 test):
- AC1: dòng "<A> + <B>", "46,1% tin có cả hai (41/89)", đúng thứ tự và số dòng của API (tối đa 10); heading "Kỹ năng hay đi cùng nhau"; dòng phụ "Trong 89 tin entry-level (Intern, Fresher, Junior) của Backend".
- ad22: sửa share/count/thứ tự trong reply thì chữ đổi theo, không chia lại, không sắp xếp lại; share `null_data` in "Chưa đủ dữ liệu (41/89)".
- AC2: `not_enough_data` -> "Chưa đủ dữ liệu (20/30)", không dòng nào.
- AC3: lọc theo react -> heading "Kỹ năng hay đi cùng React", dòng chỉ ghi kỹ năng còn lại, `allPairsHref` bỏ `skill`, `backHref` về `/ho-so-ky-nang?role=backend`; không lọc thì không có `allPairsHref`.
- ok + rỗng -> "Chưa thấy cặp nào trong dữ liệu hiện có.".
- Không chữ nào trong view chứa cụm cấm của hợp đồng (4 fixture).
- `skillPairsUrl`, `skillPairsHref`.
- `fetchSkillPairs`: envelope đúng -> ok; `n_by_measure.skill_count` lệch `data.n` -> unreadable; dưới ngưỡng mà có cặp -> unreadable; lọc mà `skills[0]` khác kỹ năng lọc -> unreadable; lỗi `unknown_cell` -> error, `retryable: false`.

Màn (`tests/gh117-skill-pairs-screen.test.tsx`, 13 test):
- AC1 (danh sách, thứ tự, dòng phụ, link về hồ sơ, request `{role}`), ad22 (số trên màn là số API), nguồn/ngày/ghi chú meta, cụm cấm không xuất hiện trên màn.
- AC2: `pairs-not-enough` "Chưa đủ dữ liệu (20/30)", không list, không `\d,\d%`.
- AC3: `?skill=react` gọi API có `skill`, heading, dòng là kỹ năng còn lại, link "Xem mọi cặp của vai trò"; lọc không có cặp -> câu rỗng.
- Vai trò lạ / thiếu: câu báo, link "Hồ sơ kỹ năng", không gọi API, không in mã lạ.
- Lỗi mạng -> "Thử lại" -> tải lại (2 request); `unknown_cell` không có nút thử lại.
- AC3 từ hồ sơ kỹ năng: mỗi dòng có link "Hay đi cùng" -> `/ky-nang-di-cung?role=backend&skill=java`, tick và "Xem lộ trình học" còn; link "Xem kỹ năng hay đi cùng nhau" -> `/ky-nang-di-cung?role=backend`.

## RED (đã chạy thật)
`npx vitest run tests/gh117` trước khi có code: 2 file fail, 0 test chạy (25 test được viết: 12 + 13). Lý do: `Failed to resolve import "@/lib/skill-pairs"` và `@/app/ky-nang-di-cung/page` (module chưa tồn tại). Lưu ý: RED ở mức không nạp được module, chưa phải từng assertion.

## GREEN
Sau khi thêm `lib/skill-pairs.ts`, `lib/skill-pairs-view.ts`, trang, màn, link ở hồ sơ kỹ năng: `npx vitest run tests/gh117` -> 2 file, 25/25 pass.

## Đợt sửa test cũ (ghi rõ, không phải RED mới của #117)
Thêm link "Hay đi cùng" vào mỗi dòng làm 3 assertion của `tests/fr22-mo-lo-trinh-tu-ky-nang.test.tsx` (#153) hỏng, vì chúng đòi dòng đã tick "không có link nào" và dòng chưa tick "đúng một link" (`queryByRole("link")` rộng). Chạy toàn bộ: 3 fail (2 test-case trên + 1 ở `fr18-fr19-us-a2-ac.test.tsx` do tên link bị gắn thêm chữ sr-only, đã bỏ chữ đó). AC của #153 (không có liên kết LỘ TRÌNH ở dòng đã tick) vẫn đúng; đã thu hẹp 3 assertion ở dòng 53, 64, 66 để chỉ xét link tên /lộ trình/. Sau đó toàn bộ: 58 file, 738/738 pass.

## Kiểm toàn bộ (trong `web/`)
- `npx vitest run`: 58 file, 738 test pass.
- `npx tsc --noEmit`: sạch.
- `npm run lint`: sạch.
- `npm run build`: thành công, có route `/ky-nang-di-cung`.
- `web/tsconfig.tsbuildinfo` đã revert.


## Đợt 2026-12-08 sửa review

Lệnh: như mục "Lệnh test" (Python), `cd web && npx vitest run` (web). Postgres `haido_test` cổng 5433.

### Hành vi sửa và RED/GREEN

1. **Cùng snapshot với `skill-rates`**: `skill_pairs` dùng `_latest_with_skill_rates`; có hàng cặp ở snapshot đó thì phục vụ; không có hàng nào mà có ô entry `n_scanned >= min_sample` thì 404 `unknown_cell`; không thì phục vụ. Test mới (hàng thật ở hai snapshot): `test_ad17_gh117_cung_snapshot_voi_skill_rates_khong_tron_hai_snapshot`, `..._snapshot_moi_nhat_chua_tinh_cap_va_co_o_du_mau_thi_404_...`, `..._khong_o_nao_du_mau_va_khong_cap_thi_phuc_vu_not_enough_data`.
2. **`n_scanned` khớp `stat_skill_rates`**, `_entry_scanned` đọc một cột `.limit(1)` thay `MAX`: `test_ad17_gh117_n_scanned_cua_cap_lech_skill_rates_la_loi_may_chu`; `test_ad7_gh117_duong_doc_cap_khong_dung_max_min_sum_avg_count_hay_group_by` (AST từng hàm của đường đọc cặp).
3. **Mã đã lưu ngoài từ vựng**: bỏ cặp, ghi cảnh báo, không 500: `test_ad17_gh117_ma_ky_nang_cu_ngoai_tu_vung_bi_bo_khong_lam_500`.
4. **Web chọn kỹ năng khác mã lọc**: `ad17 gh117 ac3: lọc thì dòng ghi kỹ năng khác với kỹ năng lọc...`.
5. **Tên truy cập** `Hay đi cùng <kỹ năng>`: assert `getByRole("link", { name: "Hay đi cùng Java" })` trong `ad17 gh117 ac3: mỗi dòng kỹ năng...`.
6. **Fixture web sinh từ API giả**: `test_ad17_fixture_web_khop_response_skill_pairs` (4 ca); bốn file `skill-pairs-*.json` mới thay bốn file viết tay; test web đọc theo (không đủ dữ liệu: "Chưa đủ dữ liệu (12/30)").
7. **Mã trong tên test**: mọi test gh117 (Python và web) mang `ad4`/`ad5`/`ad7`/`ad17`/`ad22`/`ad25`; spec không còn nhắc `web/tests/gh186-*`.

RED thật (chạy trước khi sửa mã, Postgres thật):
- Python: `tests/tools/test_gh117_ad7.py tests/api/test_gh117_skill_pairs_stat.py tests/api/test_gh117_skill_pairs.py tests/db/test_gh117_skill_pairs_table.py`: **6 failed, 28 passed**: một test AD-7 (`func.max` ở `_entry_scanned`), `n_scanned` lệch (được chấp nhận 200), cùng snapshot (rơi về snapshot cũ), 404 trước 0017 (phục vụ snapshot cũ), `not_enough_data` ở snapshot mới (trước đó 404), mã ngoài từ vựng (500). (Lần chạy đầu của bộ này có 5 failed vì regex AD-7 bị hỏng bởi `` trong script sinh file; đã sửa trước khi tính RED.)
- Fixture: `tests/api/test_ad17_web_fixtures.py -k skill_pairs`: **4 failed** (chưa có file fixture khớp), sau khi sinh file: 53 passed.
- Web: `npx vitest run tests/gh117`: **1 failed** (kỹ năng khác mã lọc: hàng hiện "SQL" thay vì kỹ năng kia khi `skills` đảo chỗ); khi bỏ tạm `aria-label` khỏi `skill-list.tsx`: **1 failed** (không có link tên "Hay đi cùng Java").
- Test cũ chạy trên mã web mới: `fr22-mo-lo-trinh-tu-ky-nang` (bản `origin/main`) và `fr18-fr19-us-a2-ac` (bản `origin/main`): **3 failed, 12 passed** ("Found multiple elements with the role link"; "expected <a> to be null"), sau đó thu hẹp truy vấn về `name: /lộ trình/` (dòng 49, 53, 64, 66 của fr22; dòng 118 của fr18): xanh.

### RED trung thực của test head Alembic

Chép bản `origin/main` của 9 file test (`test_ad4_snapshot_schema`, `test_dat20_stat_tables`, `test_dat29_stat_skill_rates`, `test_fr33_stat_city_shares_level`, `test_fr33_stat_years`, `test_gh115_language_columns`, `test_gh164_work_model_columns`, `test_gh283_facts_labels`, `test_gh285_fact_city`) vào thư mục tạm ngoài cây và chạy với cây hiện tại (`PYTHONPATH=. uv run pytest <thư mục> -c pyproject.toml --rootdir . --import-mode=importlib`): **10 failed, 55 passed**. 8 test head Alembic đỏ vì `['0017_haido_skill_pairs'] == ['0016_merge_user_data_language']` sai; 2 test của `test_ad4_snapshot_schema` đỏ vì tập bảng thiếu `stat_skill_pairs`. Vậy 5 dòng bị cắt của lần RED đầu đúng là các test head này; các ghi chú ở 38 issue cũ (8 test head, "không test nào đỏ vì hành vi đổi") đúng nên không sửa lời.

### GREEN

- `tests/api`: **1552 passed** (128 s).
- `uv run pytest -q tests/steps tests/db tests/tools tests/domain | tail -15` (chạy lại đúng lệnh này một lần): **1177 passed, 1 warning in 605,60 s**. `test_gh164_work_model_steps.py::test_gh164_aggregate_bon_so_cong_bang_n_va_null_la_unstated` không lỗi lại lần này, nên chưa tái hiện được lần đỏ trước (một lần đỏ, một lần xanh, chưa tìm ra nguyên nhân; không có traceback lần này).
- Phần còn lại (`tests` bỏ `api`, `steps`, `db`, `tools`, `domain`): **464 passed** (81 s).
- Web: `npx vitest run`: 58 file, **739 passed**; `npx tsc --noEmit` sạch; `npm run lint` sạch; `npm run build` thành công; `web/tsconfig.tsbuildinfo` đã revert.
- `uv run ruff check haido_api haido_core tests`: All checks passed. `tools/gates/check_gates.py`: 10 gates, 10 pass. `docs/api/openapi.json`: sinh lại bằng `HAIDO_UPDATE_OPENAPI=1`, không đổi thêm ở đợt này.

## Đợt 2026-12-08 (#118)

Lý do sửa: #118 sửa file mà issue này từng đụng: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `level_ladder`); `haido_api/market_source.py` (thêm phương thức `level_ladder` vào giao diện); `haido_api/routes/market.py` (thêm route `/level-ladder`); `haido_api/schemas/market.py` (thêm schema `LevelLadderData` và `RISE_LIMIT`); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`); `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/level-ladder`; ô mọi cấp của dữ liệu mẫu có cơ cấu cấp); `tests/api/test_ad17_ordinal_allowlist.py` (thêm `LadderLevel.count`, `LadderLevel.n_scanned`, `LevelLadderData.n_total`); `tests/api/test_ad17_routes.py` (thêm `/api/v1/level-ladder` vào danh sách route và yêu cầu AD-17); `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `level-ladder`; các ca cũ không đổi); `web/app/components/skill-profile/skill-profile-screen.tsx` (tác nhân web thêm liên kết "Xem từ Intern lên Lead"; phần còn lại không đổi). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`).

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json`, `haido_api/schemas/market.py` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.

## Đợt 2026-12-08 (#139 AC2)

Lý do: cổng FR-22 mở rộng sang tín hiệu và câu nhận định, `deferred.json` bỏ mục `FR-22`. Không đổi hành vi hay AC của issue này, nên không có RED mới. RED/GREEN: `specs/139-cong-tat-dinh-lo-trinh/tdd.md`, đợt 2026-12-08; `check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt 2026-12-08 (#125)

Lý do: #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `posting-check`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Không thêm test cho issue này. RED: không có (không đổi hành vi của issue này). GREEN: `uv run --frozen pytest -q tests` 2881 passed, 541 skipped (test Postgres bỏ qua vì không có DB); `check_gates.py` 10 pass.

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `docs/api/openapi.json`, `docs/api/envelope-meta.md`, `tests/api/test_ad17_ordinal_allowlist.py` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_core/db/tables.py` (thêm bảng `stat_posting_distributions`); `haido_core/db/snapshot_store.py` (`replace_stats` nhận thêm `posting_distributions` (xóa, kiểm tổng, ghi cùng transaction)); `haido_core/steps/aggregate.py` (bước `aggregate` ghi thêm phân bố số năm và số kỹ năng của ô); `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)); `tests/db/test_ad4_snapshot_schema.py` (thêm bảng vào danh sách); `tests/db/test_gh117_skill_pairs_table.py` (head Alembic không còn là 0017); `tests/db/test_dat20_stat_tables.py` (head Alembic 0017 → 0018); `tests/db/test_dat29_stat_skill_rates.py` (head Alembic 0017 → 0018); `tests/db/test_fr33_stat_city_shares_level.py` (head Alembic 0017 → 0018); `tests/db/test_fr33_stat_years.py` (head Alembic 0017 → 0018); `tests/db/test_gh115_language_columns.py` (head Alembic 0017 → 0018); `tests/db/test_gh164_work_model_columns.py` (head Alembic 0017 → 0018); `tests/db/test_gh283_facts_labels.py` (head Alembic 0017 → 0018); `tests/db/test_gh285_fact_city.py` (head Alembic 0017 → 0018). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/envelope.py`, `haido_core/steps/aggregate.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).

## Đợt 2026-12-10 (#132, DEC-6): câu dẫn không có chữ số

Lý do: DEC-6 (#132) đòi màn của #110, #114, #117, #118 có test bảo đảm câu không chứa chữ số ngoài ô số; #117 và #118 chưa có test này.

Lệnh: `cd web && npx vitest run tests/gh117-skill-pairs-screen.test.tsx tests/gh118-level-ladder-screen.test.tsx -t dec6`

Hành vi: mọi `h1`, `h2`, `h3`, `p` ngoài ô số (bảng, `data-number-cell`, khung "Nguồn và lưu ý", dòng "Chưa đủ dữ liệu (X/30)"), kể cả câu trong danh sách (vd. "Không có kỹ năng nào tăng tỷ lệ ở bước này."), không có chữ số, ở ca đủ mẫu và ca chưa đủ mẫu. Hàm kiểm chung: `web/tests/helpers/dec6.ts` (`sentencesWithDigits`).

RED (chạy thật): 2 failed. Câu dẫn nhúng số tin: "Trong 52 tin entry-level (Intern, Fresher, Junior) của Backend" (#117) và "Số tin theo cấp bậc, toàn quốc, trong 157 tin của vai trò" (#118).

Sửa: câu dẫn bỏ số ("Trong các tin entry-level (Intern, Fresher, Junior) của Backend", "Số tin theo cấp bậc của vai trò, toàn quốc"); số tin sang ô số riêng `nText` "Tính trên <n> tin" (`data-number-cell`, cùng kiểu với `nText` của lộ trình học #121; dòng số của từng cặp ở #117 cũng gắn `data-number-cell`). Số vẫn là `data.n` / `data.n_total` của API (AD-22). Sửa test cũ in câu dẫn cũ: `gh117-skill-pairs-screen`, `gh117-skill-pairs-view`, `gh118-level-ladder-screen`, `gh118-level-ladder-view`.

Review (1 Sonnet): thu hẹp miễn trừ của helper (bỏ `ol`/`ul`, khung nguồn nhận theo tiêu đề "Nguồn và lưu ý"), thêm kiểm câu ở ca bước rỗng của #118, chữ ô số đổi sang `text-text-secondary` cho đủ tương phản.

GREEN: hai test dec6 qua; toàn bộ web `npx vitest run` 67 file, 861 passed; `tsc --noEmit`, `lint`, `build` sạch.
