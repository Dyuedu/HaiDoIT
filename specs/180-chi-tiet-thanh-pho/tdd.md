# TDD: hình response chi tiết thành phố và số giả (#180)

Theo `docs/templates/test-driven-tdd/test-driven-development.md`. Test của bản giả không cần DB; test `stat` (#181, cùng đợt) cần Postgres thật (`HAIDO_TEST_DATABASE_URL` trỏ DB `*_test`, host `127.0.0.1`).

Lệnh:

```text
uv run pytest tests/api/test_fr34_city_detail.py tests/api/test_fr34_city_detail_stat.py tests/api/test_ad17_routes.py tests/api/test_ad17_meta_nguon_stat.py tests/api/test_ad17_web_fixtures.py tests/deploy/test_gh180_city_detail_nguon_prod.py tests/deploy/test_gh309_*.py -q
uv run pytest -q
uv run ruff check .
uv run python tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24
(trong web/) npx vitest run ; npx tsc --noEmit ; npx eslint .
```

## Các hành vi

`tests/api/test_fr34_city_detail.py` (bản giả, qua `TestClient`):

1. Hình `{data, meta}`, mặc định `level = entry`, `total_cell_id = ha_noi.all.entry`, qua `Envelope[CityDetailData]`.
2. Thứ tự vai trò `n` giảm dần rồi mã; vai trò 0 tin bị bỏ.
3. Vai trò dưới 30: có `value`, `low_sample_shown`, `composition_share` (FR-33, NFR-8).
4. `entry_share` tính trên ô mọi cấp; `level=all` cho cùng số.
5. `work_model` đủ mẫu: bốn tỷ trọng cộng bằng 1, không ghi không là onsite, `work_model_stated` ở meta.
6. `work_model` theo vai trò; `roles` không đổi.
7. Dưới 30 tin có ghi: ba kiểu `null_data`, `unstated` hiện, `note`, X = 18.
8. Chưa đo: `not_measured`, bốn tỷ trọng `null`.
9. Mốc số năm thêm `.y1` vào mã ô; meta như `city-shares`.
10. 422 cho mã lạ hoặc thiếu; 404 `unknown_cell` kèm ngày cho thành phố không có mục và vai trò 0 tin.
11. `build_city_detail` từ số đếm thô; schema bắt sai thứ tự vai trò và kiểu làm việc không cộng bằng 1; không có tin nào là `UnknownCell`.

Các file khác: `test_ad17_routes.py` (route vào `SAMPLE_QUERY`), `test_ad17_meta_nguon_stat.py` (vào `REAL`), `test_ad17_web_fixtures.py` (bốn fixture web bằng response API giả), `tests/deploy/test_gh180_city_detail_nguon_prod.py` và `test_gh309_*` (prod `stat`, demo và loadtest `stat`, local `fake`), `web/tests/gh180-city-detail-client.test.ts` (URL, bộ kiểm hợp đồng, lỗi không thử lại, `workModelStated`, `roleProfileHref`).

## RED

Chạy 2026-12-03, sau khi viết test của #180 và #181, trước khi viết code (route, schema, `haido_api/city_detail.py` chưa có):

- `uv run pytest <các file trên> tests/api/test_fr33_city_shares_level.py -q --continue-on-collection-errors` → 24 failed, 178 passed, 1 error. Error: `test_fr34_city_detail.py` không import được (`haido_api.city_detail` chưa có), nên các test của file này chưa chạy. 24 failed: 14 ở `test_fr34_city_detail_stat.py` (404 `not_found`, route chưa có), 4 ở `test_ad17_web_fixtures.py` (404, fixture web chưa có), 3 ở `test_gh180_*` (thiếu `SOURCE_ENV["city_detail"]` và biến compose), 2 ở `test_ad17_meta_nguon_stat.py` và 1 ở `test_ad17_routes.py` (route còn thiếu trong app). Các test cũ xanh sẵn vì `create_app` nhận khóa thừa.
- `npx vitest run tests/gh180-city-detail-client.test.ts` → 1 file failed, không import được `../lib/city-detail`.

## GREEN

Sau khi viết `MeasureKind.WORK_MODEL_SHARE`, schema, `build_city_detail`, bản giả, bản thật, route, compose, web và tài liệu:

- Lệnh đầu (kèm `test_fr33_city_shares_level.py`) → 227 passed. Hai lần sửa trong lúc làm: `CellMeta` cần `insufficient_by_measure` cùng khóa với `n_by_measure`; test `create_app` của `test_ad17_routes.py` thiếu `city_detail`.
- Vitest của #180 → 8 passed; `tsc` và `eslint` sạch cho `web/lib/city-detail.ts`.
- Toàn bộ (lần 1): 3 failed, 2496 passed: kind mới làm đỏ 2 test của `test_ad17_display_policy.py` (bảng DUOI_NGUONG thiếu `work_model_share`) và `test_gh164_ad7_work_model.py` (nơi đọc bốn cột); sửa hai test và `ruff --fix` (thứ tự import). Chạy lại `tests/domain`, `tests/tools` và hai file mới: xanh. `ruff`, 10 cổng, vitest 562 passed, `tsc`, `eslint` sạch.

## Mutation

Mỗi mutant chạy `test_fr34_city_detail.py` và `test_fr34_city_detail_stat.py`, rồi khôi phục file đúng như cũ (so `cmp` với bản sao):

1. `StatMarket.city_detail` chọn snapshot theo cấp `all` thay vì `level` → 4 failed (AC 1 của #181: cùng snapshot với `city-shares`).
2. `entry_share` lấy mẫu số ở ô cấp đang lọc thay vì ô mọi cấp → 3 failed.
3. Cỡ mẫu của `remote`, `hybrid`, `onsite` là `n` của ô thay vì số tin có ghi → 3 failed.
4. Thứ tự vai trò `n` tăng dần → 22 failed (Envelope và test thứ tự).
5. `display` của dòng vai trò theo `n` của thành phố thay vì `n` của ô → 19 failed.
Cả năm bị bắt.

## Các issue cũ

Các file chung với issue cũ có `specs/` được thêm một dòng "Đợt 2026-12-03 (#180, #181)" ở cuối `tdd.md` bằng script (hành vi không đổi; riêng #164 là dòng "sửa test chung" về nơi đọc bốn cột kiểu làm việc): 102, 103, 106, 144, 145, 146, 147, 148, 149, 150, 151, 163, 164, 166, 168, 205, 212, 213, 216, 217, 230, 262, 273, 280, 284, 285, 309, 327, 328, 342, 343, 350. Issue cũ chưa có `specs/` và chạm các file này: #1, #2, #46, #93, #113, #140, #162, #259, #263 (ghi tên trong mô tả PR).

## Đợt review (2026-12-03)

Sửa sau review của cùng nhánh; quyết định thiết kế đã được người dùng duyệt (mã lưu ý cố định). Không đổi AC của issue #180.

**Hành vi mới** (`test_fr34_city_detail.py`, `test_fr34_city_detail_stat.py`, `tests/tools/test_gh164_ad7_work_model.py`, `tests/tools/test_gh180_spec_records.py`, `web/tests/gh180-city-detail-client.test.ts`):

1. `work_model.note = unstated_not_onsite` luôn có khi `measured`; `mostly_unstated` đúng khi `unstated * 2 > n` (n + 1 là `true`, đúng một nửa là `false`); `not_measured` thì cả hai `null`.
2. Thiếu ô mọi cấp hoặc ô `entry` (kể cả `level=all` của thành phố không có ô entry): `entry_share` là `null_data`, không 500; ô entry nhiều hơn ô mọi cấp vẫn là `RuntimeError`.
3. NULL một phần chỉ bị kiểm ở ô `work_model` đang đọc (500); ở ô vai trò khác trang vẫn 200. Ô tổng đo, ô vai trò NULL cả bốn và `role=` đặt: `not_measured`.
4. AD-7: chỉ `haido_api/city_detail_read.py` được nhắc bốn cột; cấm `sum(`, `count(`, `group by` cạnh bốn cột ở mọi file `haido_api`.
5. Test bổ sung: snapshot thiếu `stat_sources` bị bỏ; snapshot mới có ô thành phố ở `entry` nhưng không có `stat_city_shares` thì lấy snapshot cũ như `city-shares`; ngưỡng 29/30 tin có ghi; cùng `cell_id` thì `display` bằng `city-shares` (dòng qa); `Envelope` đòi `work_model_stated`.
6. Web: bắt buộc `meta.cells[work.cell_id].n_by_measure.work_model_stated`; bốn tỷ trọng cộng bằng 1 (sai số 1e-9) khi cùng hiện; tỷ trọng vai trò không quá 1; `note` và `mostly_unstated` khớp; `entry_share` `null_data` trỏ ô entry khi thiếu ô.
7. Bản giả có `ho_chi_minh`, `remote`, `abroad`, `unknown` ở `entry`; fixture web sinh lại (tám file). Mục `tdd.md` của 31 issue cũ có kết quả chạy thật thay cho dòng "xanh".

**RED** (trước khi sửa code): `uv run pytest tests/api/test_fr34_city_detail.py tests/api/test_fr34_city_detail_stat.py tests/tools/test_gh164_ad7_work_model.py tests/tools/test_gh180_spec_records.py -q` → 23 failed, 41 passed: 13 ở file bản giả (`mostly_unstated` chưa có, ô thiếu ném `RuntimeError`, schema chưa bắt), 7 ở file `stat` (note luôn có, 500 cho NULL một phần ở ô vai trò không dùng, ô thiếu), 2 ở AD-7 (`city_detail_read.py` chưa có) và 1 ở `test_gh180_spec_records.py` (31 file còn dòng "xanh"). Bản giả cho bản đồ: `test_fr34_city_detail.py` + `test_ad17_web_fixtures.py` → 12 failed (4 mã chưa có mục, 4 fixture mới chưa có, 4 fixture cũ lệch vì `mostly_unstated`). Vitest → 5 failed ở file `gh180` (không import được fixture mới, thiếu `work_model_stated`, tổng khác 1, `note`, `mostly_unstated`).

**GREEN**: ba file Python đầu → 63 passed; `test_fr34_city_detail.py` + `test_ad17_web_fixtures.py` → 86 passed; vitest `gh180` → 13 passed. Ba lỗi gặp khi làm: `Envelope` bắt `null_data` của `entry_share` trỏ ô mọi cấp có n ≥ 30 (nên khi thiếu ô entry, `share.cell_id` trỏ ô entry với `n = 0`); CHECK `stat_cells_work_model_sum` cấm NULL một phần nên test bỏ CHECK để dựng dữ liệu hỏng; lời chú trong module đọc nhắc `group by` làm đỏ chính cổng mới. Toàn bộ: 2532 passed, `ruff`, mười cổng, vitest, `tsc`, `eslint` sạch.

**Mutation** (mỗi mutant chạy các file trên, rồi khôi phục và so từng byte với bản sao):

| # | Mutant | Kết quả |
|---|---|---|
| 2a | `note` chỉ có khi hơn nửa không ghi | 37 failed |
| 2b | `mostly_unstated` dùng `>=` | 2 failed |
| 3 | thiếu ô thì ném `RuntimeError` | 4 failed |
| 4 | kiểm NULL một phần ở mọi hàng đọc | 2 failed |
| 4b | bỏ kiểm NULL một phần ở ô đang đọc | 1 failed |
| 5a | `sum(remote_n)` trong `stat_market.py` | 3 failed |
| 5b | nhắc `onsite_n` trong `stat_market.py` | 2 failed |
| 7a | web bỏ kiểm `work_model_stated` | 1 failed |
| 7b | web bỏ kiểm tổng bằng 1 | 1 failed |
| 7c | web dung sai 1e-2 | sống ở lần đầu (lệch 0,01 đúng bằng dung sai); thêm ca lệch 1e-6 thì 1 failed |
| 7d | web bỏ kiểm `mostly_unstated` | 1 failed |

## Đợt (2026-12-04): gọn gốc repo của #369

Lý do: #369 xoá `haido_pipeline/`; test AD-7 của #164 (vào `main` cùng lúc) vẫn liệt kê thư mục đó.

- RED: sau khi rebase lên `main`, `uv run pytest -q -x` → 1 failed: `test_gh369_khong_con_haido_pipeline_va_loadtest_o_goc` chỉ ra `tests/tools/test_gh164_ad7_work_model.py: haido_pipeline`.
- GREEN: bỏ `haido_pipeline` khỏi danh sách quét; `uv run pytest -q tests/tools/test_gh369_goc_repo.py tests/tools/test_gh164_ad7_work_model.py` → xanh.

## Đợt #371 (2026-12-05)

Lý do: #371 (DEC-14) bỏ bước giảng viên rà soát nội dung lộ trình và sửa các file chung với issue này. Hành vi và AC của issue này không đổi. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt #234 (2026-12-05)

Lý do: `StatMarket.posting_check` có số thật; sửa chú thích và mô tả 503 ở file chung (`haido_api/stat_market.py`, `routes/market.py`, `market_source.py`, compose) và cổng FR-22. Hành vi và AC của issue này không đổi, nên không có RED mới. Toàn bộ test cũ vẫn xanh (kết quả ở `specs/234-soi-tin-that/tdd.md`).

## Đợt 2026-12-07 (#115, review fixes)

Lý do sửa: #115 sửa file mà issue này từng đụng: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/fake_market.py` (thêm `language_shares` cho bản giả); `haido_api/fixtures/fake_market.json` (thêm khối `language_shares`); `haido_api/market_source.py` (thêm phương thức `language_shares` vào giao diện); `haido_api/routes/market.py` (thêm route `/language-shares`); `haido_api/schemas/market.py` (thêm schema ngoại ngữ); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`); `haido_core/domain/display_policy.py` (thêm kiểu số `language_share`); `haido_core/domain/envelope.py` (thêm khóa `language_scanned` của `n_by_measure`); `web/lib/city-shares.ts` (thêm `language_share` vào `MeasureKind`). Hành vi và AC của issue này không đổi.

Test riêng của issue này (file do issue này thêm) không đổi, nên đợt này không có RED hay GREEN riêng của issue này. Các test đó chỉ được chạy lại trong lần chạy toàn bộ cuối đợt và xanh (số liệu ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`).

Test dùng chung mà issue này từng đụng và #115 đổi (RED/GREEN của chúng ghi ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`, không tính cho issue này): `tests/api/test_ad17_meta_nguon_stat.py`; `tests/api/test_ad17_routes.py`; `tests/api/test_ad17_web_fixtures.py`; `tests/domain/test_ad17_display_policy.py`.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`envelope-meta`, `fake_market.py`, `openapi.json`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-08 (#117)

Lý do sửa: #117 sửa file mà issue này từng đụng (file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `skill_pairs` và cập nhật `_note`); `haido_api/market_source.py` (thêm phương thức `skill_pairs` vào giao diện); `haido_api/routes/market.py` (thêm route `/skill-pairs`); `haido_api/schemas/market.py` (thêm schema `SkillPairsData`); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`); `haido_core/domain/display_policy.py` (thêm loại `pair_share`); `haido_core/domain/envelope.py` (`pair_share` là loại tỷ lệ có mẫu `skill_count`) | file test: `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/skill-pairs` và một hàng cặp vào dữ liệu mẫu); `tests/api/test_ad17_routes.py` (thêm `/api/v1/skill-pairs` vào danh sách route và mẫu cỡ riêng của `pair_share`); `tests/domain/test_ad17_display_policy.py` (thêm `pair_share` vào bảng dưới ngưỡng)). Hành vi và AC của issue này không đổi. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).


## Đợt 2026-12-08 (#117, web)

Lý do sửa: #117 sửa file web mà issue này từng đụng: `web/lib/city-shares.ts` (thêm `"pair_share"` vào `MeasureKind` (chỉ thêm)). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi, nên không có RED riêng; GREEN: `cd web && npx vitest run` xanh (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).


## Đợt 2026-12-08 (#117, fixture web)

Lý do sửa: #117 thêm bốn ca `skill-pairs` vào `tests/api/test_ad17_web_fixtures.py` (thêm bốn ca `skill-pairs` so fixture của web với response của API giả; các ca cũ không đổi). Hành vi và AC của issue này không đổi; các ca cũ của file vẫn xanh (`uv run pytest -q tests/api/test_ad17_web_fixtures.py`: 53 passed). RED của bốn ca mới: 4 failed khi chưa có file fixture khớp (ghi ở `specs/117-ky-nang-di-cung/tdd.md`).

## Đợt 2026-12-08 (#118)

Lý do sửa: #118 sửa file mà issue này từng đụng: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `level_ladder`); `haido_api/market_source.py` (thêm phương thức `level_ladder` vào giao diện); `haido_api/routes/market.py` (thêm route `/level-ladder`); `haido_api/schemas/market.py` (thêm schema `LevelLadderData` và `RISE_LIMIT`); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`); `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/level-ladder`; ô mọi cấp của dữ liệu mẫu có cơ cấu cấp); `tests/api/test_ad17_routes.py` (thêm `/api/v1/level-ladder` vào danh sách route và yêu cầu AD-17); `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `level-ladder`; các ca cũ không đổi). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`).

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json`, `haido_api/schemas/market.py` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.

## Đợt 2026-12-08 (#125)

Lý do: #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `posting-check`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Không thêm test cho issue này. RED: không có (không đổi hành vi của issue này). GREEN: `uv run --frozen pytest -q tests` 2881 passed, 541 skipped (test Postgres bỏ qua vì không có DB); `check_gates.py` 10 pass.

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `config/rules.toml`, `docs/api/openapi.json`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `haido_core/domain/envelope.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).
