# TDD: Thêm bảy vai trò vào danh sách vai trò (#284)

## Lệnh test

```bash
export HAIDO_TEST_DATABASE_URL=postgresql+psycopg://haido:haido_local@127.0.0.1:5433/haido_test
uv run pytest tests/deploy/test_gh284_vai_tro_moi.py tests/deploy/test_gh162_ban_do_doc_snapshot_that.py \
  tests/steps/test_gh284_aggregate_vai_tro_moi.py -q
npx vitest run tests/fr33-role-chips-new-roles.test.tsx   # trong web/
```

## Danh sách hành vi

1. `roles` của config có 17 mã theo thứ tự đã chốt; chip web là `all` cộng 17 mã đó, nhãn tiếng Việt.
2. Mỗi nhãn vai trò của bộ phân loại có mã riêng trong `[labels.role]`; `[report_as]` rỗng; `classify_version` không đổi.
3. Tin của vai trò mới vào ô của mã đó; `other` chỉ còn chức danh chung.
4. Vai trò mới có đủ hàng theo cấp, số năm, phạm vi; API trả 200 và làm mờ thành phố dưới 30 tin như vai trò cũ.
5. Bản giả có city-shares (`all` và `entry`) và dòng `newcomer_roles` cho mỗi mã mới; `newcomer_roles` theo thứ tự `roles`; fixture web sinh lại khớp.
6. Bộ chọn vai trò: 18 nút, `flex-wrap`, Tab đi qua đủ, 360px không cuộn ngang.

## RED (2026-11-13)

Chạy thật, code và config chưa đổi.

- `uv run pytest tests/deploy/test_gh284_vai_tro_moi.py tests/deploy/test_gh162_ban_do_doc_snapshot_that.py tests/steps/test_gh284_aggregate_vai_tro_moi.py -q` → **7 failed, 7 passed**: 4 test deploy (`roles` 10 mã, `report_as` còn bảy dòng, chip web 11, bản giả không có mã mới), 3 test bước aggregate (không có hàng `fullstack`, `data_scientist`…; API 404 cho `role=fullstack`). 7 test của #162 xanh (web và config vẫn khớp nhau ở 10 mã).
- `npx vitest run tests/fr33-role-chips-new-roles.test.tsx` → **2 failed, 1 passed**: 11 nút thay vì 18, không có nút "Fullstack". Test Tab xanh sẵn vì nó chỉ kiểm thứ tự focus giữa các nút đang có.

## GREEN (2026-11-13)

- `config/rules.toml`: 17 mã, bảy nhãn mới, `config_version` `2026-11-13.2`. `config/classify.toml`: `[report_as]` rỗng, `classify_version` giữ nguyên (dòng đầu file ghi ngoại lệ cho bảng này).
- `web/lib/labels.ts`: bảy chip mới.
- `haido_api/fixtures/fake_market.json`: `city_shares` (`all` và `entry`, vì test của #163 đòi mỗi vai trò của bản giả có cả hai), ô sáu phạm vi ở hai cấp và dòng `newcomer_roles` cho bảy mã, số lấy từ snapshot 12/11 của bản sao local; file chỉ có dòng thêm. Sinh lại `web/tests/fixtures/newcomer-roles.json` từ API giả.

Sửa test trong lúc GREEN: `fr33-role-chips-new-roles.test.tsx` tìm "34 tin" nhưng màn không hiện tổng; đổi sang tìm dòng "Hà Nội: … 19 tin".

Test cũ đổi vì danh sách vai trò dài hơn (không AC nào đổi):

| Test | Issue | Vì sao |
|---|---|---|
| `tests/core/test_ad10_rules_config.py` (2 test) | #6 | Danh sách `roles` và bảng `[labels.role]` có bảy mã mới |
| `tests/core/test_gh283_classify_config.py::test_gh283_moi_nhan_vai_tro_co_ma_trong_rules_sau_report_as` | #283 | `report_as` rỗng; nhãn mới có mã riêng |
| `tests/steps/test_gh283_ingest_classify.py::test_gh283_aggregate_dung_nhan_da_luu` | #283 | Data Scientist vào `data_scientist`, không còn vào `ai_ml` |
| `tests/steps/test_dat20_aggregate_step.py::test_dat20_determinism_hai_lan_aggregate_ra_cung_hang`, `tests/test_dat20_cli.py` | #93 | Số ô 18 × 6 × 9 × 6 = 5832, tỷ trọng 18 × 5 × 9 × 6 = 4860 |
| `web/tests/fr33-city-shares-view.test.ts`, `web/tests/fr33-map-screen.test.tsx` (thứ tự Tab) | #162, #163 | Danh sách chip có 18 nút |

## Kiểm trên bản sao local và trình duyệt

Gỡ snapshot 12/11 khỏi bản sao `haido_preview` rồi chạy lại (`ingest` 14,3 giây, thêm lại 6255 dữ kiện vì snapshot bị gỡ; `aggregate` 4,0 giây, 5832 ô, 4860 tỷ trọng). Mỗi vai trò (cụm, mọi cấp / mới vào nghề): BA / PO / PM 791 / 128, Hạ tầng & IT support 485 / 132, Bảo mật 186 / 36, Fullstack 179 / 34, Phát triển game 99 / 43, UI/UX 77 / 21, Khoa học dữ liệu 28 / 5. `other` từ 2044 xuống **227** (6,1% của 3748 cụm IT; SC-001 đạt).

Chrome headless qua DevTools Protocol, khung 360 × 780, `http://localhost:3000`: 18 chip vai trò, chip thấp nhất 44px, `scrollWidth` 360 / `clientWidth` 360 trước và sau khi bấm "Fullstack"; bấm "Fullstack" thì chip được chọn và dòng Hà Nội hiện "70,6%, 24 tin. Cỡ mẫu nhỏ (n = 24 < 30)".

## Kết quả cuối

| Lệnh | Kết quả |
|---|---|
| `uv run pytest -q` (Postgres local) | **908 passed** |
| hai lượt `-m determinism` | 6 passed mỗi lượt |
| `uv run ruff check .` | All checks passed |
| cổng `--require AD-1 AD-17 AD-25 AD-2 AD-7` | 8 pass, 2 skip, 0 fail |
| `npx vitest run` (web) | **163 passed** |
| `npm run lint`, `npx tsc --noEmit`, `npm run build` | sạch |

## Đợt 2026-11-13 — #285 34 tỉnh, Remote, Nước ngoài

Lý do: #285 đổi mã nơi (bản giả thay `other` bằng `hai_phong`, thêm `remote`, `abroad` cho mọi vai trò, kể cả bảy vai trò mới). Không AC nào của issue này đổi.

- RED: `test_gh284_vai_tro_moi_co_du_hang_theo_cap_so_nam_pham_vi` đỏ vì số hàng mỗi vai trò nay là `always_cities` + vn.
- GREEN: sửa kỳ vọng theo mã nơi mới; `uv run pytest -q` → 947 passed; `npx vitest run` → 166 passed.

## Đợt 2026-11-13 — #293 bộ chọn vai trò thành `<select>`

Lý do: #293 đổi 18 chip vai trò thành một `<select>`. AC cuối của #284 ("every role button is reachable by keyboard") giữ ý nghĩa: ô chọn vai trò vào được bằng Tab và đổi được bằng bàn phím (đã đo trên Edge: mũi tên xuống đổi "Tất cả" thành "Nhúng"); không có AC nào khác đổi.

- RED: `web/tests/fr33-role-chips-new-roles.test.tsx` 3/3 đỏ (`Unable to find an accessible element with the role "combobox" and name "Vai trò"`).
- GREEN: 3/3 xanh; `npx vitest run` → 197 passed; ở 360px không cuộn ngang, ô cao 44px (`specs/293-bo-loc-dropdown/tdd.md`).

## Đợt 2026-11-15 — gộp main vào #212 (thêm nguồn `learning_path`)

Lý do: nhánh #212 thêm `"learning_path": FakeMarket()` vào `tests/steps/test_gh284_aggregate_vai_tro_moi.py`; lộ trình giả coi 15 trong 17 vai trò (mọi vai trò ngoài `backend`, `data_engineer`) là `not_ready`, có test quét 17 vai trò.

- RED: không có. Hành vi của issue không đổi; test chỉ thêm nguồn `learning_path` vào lời dựng `create_app` (nếu có) hoặc chạy lại trên fixture mới.
- GREEN (chạy lại thật, 2026-11-15): `uv run pytest -q tests/steps/test_gh284_aggregate_vai_tro_moi.py tests/deploy/test_gh284_vai_tro_moi.py` → 7 passed; toàn bộ `uv run pytest -q` → 1113 passed.

## Đợt 2026-11-16 (#111): file dùng chung đổi, hành vi của issue này không đổi

Lý do: nhánh `gh-111-ho-so-ky-nang` sửa file mà issue này từng đụng: `haido_api/fixtures/fake_market.json` (thêm `skill_rates` cho mọi vai trò, #149), `haido_api/schemas/market.py`, `routes/market.py`, `market_source.py`, `fake_market.py`, `stat_market.py` (chữ ký `skill_rates` nhận `have`, #149), `haido_api/main.py` và `tests/api/test_ad17_routes.py` (route `role-for-title`, #150), `docs/api/*`. Các thay đổi chỉ chạm `skill-rates` và route mới; `city-shares`, `newcomer-roles`, `skills` và khóa trình duyệt không đổi.

- RED: không có, vì không có hành vi nào của issue này đổi.
- GREEN: `uv run pytest -q` → 1018 passed, 217 skipped; `cd web && npx vitest run` → 21 files, 281 passed; `tools/gates/check_gates.py` → 8 pass, 2 skip, 0 fail.

## Đợt 2026-11-17 (#166): file dùng chung đổi, hành vi của issue này không đổi

Lý do: #166 (hình response `skill-roles`) sửa file mà issue này từng đụng: `haido_api/fixtures/fake_market.json` (thêm mục `skill_roles` cho đủ 17 vai trò) và `tests/steps/test_gh284_aggregate_vai_tro_moi.py` (lời dựng `create_app` thêm `skill_roles`). Thay đổi: 17 vai trò của config không đổi; `skill-roles` dùng các ô `vn.<mã>.entry` mà #284 đã thêm.

- RED: không có, vì không có hành vi nào của issue này đổi; không test nào của issue này đổi kỳ vọng. RED của #166 nằm ở `specs/166-hinh-ky-nang-theo-vai-tro/tdd.md`.
- GREEN (chạy thật, 2026-11-17): `uv run pytest -q` (Postgres thật, DB `t166_test`) → 1510 passed, không skip; `cd web && npx vitest run` → 22 files, 293 passed; `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24` → 10 pass, 0 skip, 0 fail.

## Đợt 2026-11-17 (#166, đợt 2 theo review): file dùng chung đổi lần nữa, AC của issue này không đổi

Lý do: #166 đợt 2 (cỡ mẫu `skill_count` của `skill_rate`, `mentioned` theo mọi cấp, `data.level`, prod chọn nguồn `stat`) sửa thêm `haido_api/fixtures/fake_market.json`, `web/tests/fixtures/newcomer-roles.json`. 17 vai trò và số tin của `newcomer-roles` không đổi; chỉ `skill_count` của ô `vn.game.entry` ở `meta.cells` đổi.

- RED: không có, vì không có hành vi nào của issue này đổi. RED của #166 đợt 2 nằm ở `specs/166-hinh-ky-nang-theo-vai-tro/tdd.md`.
- GREEN (chạy thật, 2026-11-17): `uv run pytest -q` (Postgres thật, DB `fx166_test`, không skip) → 1538 passed; `cd web && npx vitest run` → 22 files, 298 passed; `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24` → 10 pass, 0 skip, 0 fail.

## Chạy lại (2026-11-17, #302)

#302 sửa `config/rules.toml` (`[sources].auto` thêm `topcv`, `config_version` lên `2026-11-17.1`), `tests/core/test_ad10_rules_config.py` và `tests/steps/test_ad4_ingest.py` (ví dụ nguồn chạy tay đổi từ `topcv` sang `linkedin`). Không đổi scenario của issue này.

- `uv run pytest -q` → 1018 passed, 217 skipped.

## Đợt #102 (2026-11-19): θ có phiên bản, AC của issue này không đổi

Lý do: #102 đóng băng θ (`config/theta.toml`, `theta-1` = 0,3/0,1), thêm `snapshots.theta_version` (migration 0010) và `meta.thresholds.theta_version`, sửa file mà issue này từng đụng: `config/rules.toml`, `haido_api/fixtures/fake_market.json`, `tests/core/test_ad10_rules_config.py`.
Giá trị θ không đổi nên số, nhóm và hành vi của issue này không đổi; test chỉ thêm `theta_version` vào ngưỡng hoặc đổi head migration mong đợi sang 0010. Riêng `tests/core/test_ad10_rules_config.py`: `rules.toml` không còn `theta_core`/`theta_common` nên `BASE` dùng `theta_version`, và các ca kiểm θ cũ (thiếu khóa, giá trị ngoài [0, 1], `theta_common > theta_core`) đã chuyển sang `tests/core/test_gh102_theta_dong_bang.py`, nay kiểm trên `config/theta.toml`. RED, GREEN và đột biến: `specs/102-dong-bang-theta/tdd.md`.

## Đợt #327, #328 (2026-11-19): thêm route toàn cảnh thị trường, AC của issue này không đổi

Lý do: #327 và #328 thêm `GET /api/v1/market-overview` và sửa file mà issue này từng đụng (`haido_api/schemas/market.py`, `fake_market.py`, `market_source.py`, `routes/market.py`, `stat_market.py`, `fixtures/fake_market.json`, `docs/api/envelope-meta.md`, `tests/api/test_ad17_routes.py`). Thay đổi chỉ thêm: schema, phương thức, route, một mục fixture, một dòng `SAMPLE_QUERY`; route cũ và số của chúng không đổi.

- RED và GREEN: `specs/327-tong-quan-thi-truong-api/tdd.md`. `uv run pytest -q` → 1336 passed, 304 skipped.

## Đợt sửa 2026-11-27 (#230, hình tin dán "Soi tin")

**Vì sao sửa**: #230 thêm nguồn `posting_check` vào `SOURCE_ENV`, bảng `[posting_match]` vào `config/rules.toml`, ô `vn.backend.junior` vào
`fake_market.json`, route `posting-reads` và `posting-check`. Các file của issue này bị chạm: `config/rules.toml`, `haido_api/fixtures/fake_market.json`, `tests/core/test_ad10_rules_config.py`, `tests/steps/test_gh284_aggregate_vai_tro_moi.py`.

**Hành vi của issue này**: không đổi; không AC nào của #284 đúng khác đi. Mọi thay đổi chỉ cộng thêm (khóa nguồn mới, mục cấu hình mới, ô và hàng
fixture mới, hàng tài liệu mới, nguồn `posting_check` trong các lời gọi `create_app` của test).

**RED/GREEN**: RED (chạy thật): trả 13 file test cũ dựng create_app với năm nguồn về bản ở HEAD rồi chạy với code mới thì 109 failed, 54 lỗi, 32 passed (thiếu nguồn posting_check). GREEN: sau khi thêm nguồn và sửa các file, uv run pytest -q toàn bộ được 2029 passed (không còn test nào đỏ của issue này). Chi tiết ở specs/230-hinh-soi-tin/tdd.md.

## Đợt 2026-12-01 (#164)

Sửa code dùng chung theo #164 (kiểu làm việc: `job_posting_facts.work_model`, bốn số `remote_n`, `hybrid_n`, `onsite_n`, `unstated_n` của `stat_cells`, migration 0011; `classify_version` và `config_version` của `rules.toml` cùng tăng như #283 FR-005). Hành vi của issue này không đổi, không AC nào đổi. Test "head duy nhất" và test cột của các file liên quan được cập nhật sang 0011 và cột mới. RED/GREEN của đợt này ở `specs/164-kieu-lam-viec/tdd.md`; toàn bộ test cũ của issue này vẫn xanh trong lần chạy toàn bộ cuối đợt.

## Đợt 2026-12-03 (#180, #181): thêm nguồn `city_detail`

Hành vi của issue này không đổi và các AC vẫn đúng. Các file chung bị sửa thêm cho route `city-detail` (xem `specs/180-chi-tiet-thanh-pho/`): `haido_api/fixtures/fake_market.json`, `tests/steps/test_gh284_aggregate_vai_tro_moi.py`. Kiểm lại bằng `uv run pytest -q` sau đợt review 2026-12-03: 2532 passed (chạy toàn bộ, kết quả ở `specs/180-chi-tiet-thanh-pho/tdd.md`), `ruff check .` sạch.

## Đợt 2026-12-07 (#115, review fixes)

Lý do sửa: #115 sửa file mà issue này từng đụng: `config/classify.toml` (thêm mục `[languages]`, `classify_version` thành `classify-2026-12-07.1`); `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/fixtures/fake_market.json` (thêm khối `language_shares`). Hành vi và AC của issue này không đổi.

Test riêng của issue này (file do issue này thêm) không đổi, nên đợt này không có RED hay GREEN riêng của issue này. Các test đó chỉ được chạy lại trong lần chạy toàn bộ cuối đợt và xanh (số liệu ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`).

Test dùng chung mà issue này từng đụng và #115 đổi (RED/GREEN của chúng ghi ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`, không tính cho issue này): `tests/core/test_ad10_rules_config.py`.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`openapi.json`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-08 (#117)

Lý do sửa: #117 sửa file mà issue này từng đụng (file mã/tài liệu: `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fixtures/fake_market.json` (thêm khóa `skill_pairs` và cập nhật `_note`)). Hành vi và AC của issue này không đổi. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).

## Đợt 2026-12-08 (#118)

Lý do sửa: #118 sửa file mà issue này từng đụng: `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fixtures/fake_market.json` (thêm khóa `level_ladder`). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`).

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.

## Đợt 2026-12-08 (#125)

Lý do: #125 sửa `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Không thêm test cho issue này. RED: không có (không đổi hành vi của issue này). GREEN: `uv run --frozen pytest -q tests` 2881 passed, 541 skipped (test Postgres bỏ qua vì không có DB); `check_gates.py` 10 pass.

- Đợt 2026-12-08 (#387, #388, #389): sửa `config/rules.toml`, `docs/api/openapi.json` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/openapi.json`, `haido_api/fixtures/fake_market.json`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).

Đợt 2026-12-10 (#340, #348): từ vựng đổi phiên bản (`seed-2026-12-10`, 273 mã; `skills_excluded.json` 420 dòng; fixture `skills.json` và `posting-read-*.json` sinh lại); hành vi của issue này không đổi. Xem `specs/340-lanh-dao-khong-phai-ban-lanh-dao/` và `specs/348-ma-ky-nang-sau-278/`.
