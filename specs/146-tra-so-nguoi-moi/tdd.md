# TDD: Trả số tin entry-level, tỷ lệ và n của mỗi vai trò

Theo `docs/templates/test-driven-tdd/test-driven-development.md`. Test API dùng Postgres thật (`haido_test`), dựng thẳng hàng `stat_*`. Test deploy đọc file compose.

Lệnh:

```text
HAIDO_TEST_DATABASE_URL=postgresql+psycopg://haido:haido_local@127.0.0.1:5433/haido_test uv run pytest tests/api/test_fr37_newcomer_roles_stat.py tests/deploy/test_gh146_nguoi_moi_doc_snapshot_that.py -q
```

## Các hành vi

1. `test_fr37_moi_vai_tro_cua_config_deu_co_dong`: đủ 17 mã của config; `game` vắng là 0/0, `null_data`.
2. `test_fr37_vai_tro_du_mau_khong_co_tin_entry_hien_0`: `qa` 0/35, `share = 0`, `shown`.
3. `test_fr37_vai_tro_duoi_30_tin_khong_co_ty_le_nhung_van_co_so`: `ui_ux` 3/12, `null_data`, value `null`, `level_share` của `vn.ui_ux`.
4. `test_fr37_nguong_mau_lay_tu_config`: `min_sample = 10` đổi `ui_ux` sang `shown`.
5. `test_fr37_thu_tu_dong_co_ty_le_truoc_roi_so_entry_giam_dan`: `qa`, `backend`, `devops`, `mobile`, rồi `ui_ux`, rồi phần còn lại theo mã.
6. `test_fr37_envelope_co_ngay_snapshot_nguon_va_nguon_loi`: ngày, `partial`, nguồn A–Z, nguồn lỗi.
7. `test_fr37_chua_co_snapshot_doc_duoc_la_404`: 404 `unknown_cell`.
8. `test_gh146_compose_prod_chon_nguon_stat_cho_newcomer_roles`.
9. `test_gh146_compose_local_giu_nguon_gia_cho_newcomer_roles`.

## RED (2026-11-12)

- `uv run pytest tests/api/test_fr37_newcomer_roles_stat.py -q` → 9 failed, 1 passed. Sáu test 1–6 của issue này (cùng ba test của #145) đỏ vì `StatMarket.newcomer_roles` còn là bản giữ chỗ, luôn ném `UnknownCell` → 404 (`assert 404 == 200`). Test 7 xanh ngay vì bản giữ chỗ cũng trả 404; giữ lại để khóa hành vi khi chưa có snapshot.
- `uv run pytest tests/deploy/test_gh146_nguoi_moi_doc_snapshot_that.py -q` → 1 failed, 1 passed: `compose.prod.yml` chưa có biến (`assert None == 'stat'`). Test 9 xanh ngay (local vốn không đặt biến).

## GREEN (2026-11-12)

- Hai file test trên → 12 passed.
- `uv run pytest -q` (Postgres) → 959 passed.
- `uv run ruff check .` sạch; `tools/gates/check_gates.py` → 8 pass, 2 skip, 0 fail.
- Trên DB local `haido` (bản sao prod, snapshot 12/11): 17 dòng; 16 vai trò có tỷ lệ, đứng đầu là `it_infra` 132/485 (27,2%), `ba_po_pm` 128/791, `qa` 77/292; `data_scientist` 5/28 là `null_data` và đứng cuối.

## Đợt 2026-11-13 (#148): ô hỏng entry > n

Lý do sửa: review PR #291 chỉ ra phép chia `entry_n / total_n` không có bảo vệ. Một ô hỏng làm cả danh sách 17 dòng không đọc được ở web.

- RED: `uv run pytest tests/api/test_fr37_newcomer_roles_stat.py -q` → 3 failed, 12 passed. Hai test đỏ vì `ValidationError` của `Stat` thay vì `RuntimeError` và code `invalid_response` thay vì `internal_error`; một test `DID NOT RAISE` (vai trò dưới ngưỡng, entry 20 > n 12).
- GREEN: cùng lệnh → 15 passed. `uv run pytest tests/api/test_fr37_newcomer_roles_stat.py tests/deploy/test_gh146_nguoi_moi_doc_snapshot_that.py -q` → 17 passed. `uv run pytest -q` → 964 passed.
- Chi tiết và đột biến: `specs/148-test-nguoi-moi/tdd.md`.

## Đợt 2026-11-15 — gộp main vào #212 (thêm nguồn `learning_path`)

Lý do: nhánh #212 thêm `"learning_path": fake` vào lời dựng `create_app` ở `tests/api/test_fr37_newcomer_roles_stat.py` (file dùng chung của #146); `StatMarket.newcomer_roles` và bảo vệ entry > n giữ nguyên.

- RED: không có. Hành vi của issue không đổi; test chỉ thêm nguồn `learning_path` vào lời dựng `create_app` (nếu có) hoặc chạy lại trên fixture mới.
- GREEN (chạy lại thật, 2026-11-15): `uv run pytest -q tests/api/test_fr37_newcomer_roles_stat.py tests/api/test_fr37_newcomer_roles.py tests/api/test_ad17_web_fixtures.py` → 42 passed; toàn bộ `uv run pytest -q` → 1113 passed.

## Đợt 2026-11-16 (#111): file dùng chung đổi, hành vi của issue này không đổi

Lý do: nhánh `gh-111-ho-so-ky-nang` sửa file mà issue này từng đụng: `haido_api/fixtures/fake_market.json` (thêm `skill_rates` cho mọi vai trò, #149), `haido_api/schemas/market.py`, `routes/market.py`, `market_source.py`, `fake_market.py`, `stat_market.py` (chữ ký `skill_rates` nhận `have`, #149), `haido_api/main.py` và `tests/api/test_ad17_routes.py` (route `role-for-title`, #150), `docs/api/*`. Các thay đổi chỉ chạm `skill-rates` và route mới; `city-shares`, `newcomer-roles`, `skills` và khóa trình duyệt không đổi.

- RED: không có, vì không có hành vi nào của issue này đổi.
- GREEN: `uv run pytest -q` → 1018 passed, 217 skipped; `cd web && npx vitest run` → 21 files, 281 passed; `tools/gates/check_gates.py` → 8 pass, 2 skip, 0 fail.

## Đợt 2026-11-17 (#166): file dùng chung đổi, hành vi của issue này không đổi

Lý do: #166 (hình response `skill-roles`) sửa file mà issue này từng đụng: `haido_api/stat_market.py` (thêm `StatMarket.skill_roles`), `docs/api/envelope-meta.md` (thêm mục `skill-roles` và dòng `HAIDO_MARKET_SOURCE_SKILL_ROLES`), `tests/api/test_fr37_newcomer_roles_stat.py` (lời dựng `create_app`). Thay đổi: `deploy/compose.prod.yml` vẫn đặt `stat` cho `newcomer_roles` như trước và không đặt gì cho `skill_roles`.

- RED: không có, vì không có hành vi nào của issue này đổi; không test nào của issue này đổi kỳ vọng. RED của #166 nằm ở `specs/166-hinh-ky-nang-theo-vai-tro/tdd.md`.
- GREEN (chạy thật, 2026-11-17): `uv run pytest -q` (Postgres thật, DB `t166_test`) → 1510 passed, không skip; `cd web && npx vitest run` → 22 files, 293 passed; `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24` → 10 pass, 0 skip, 0 fail.

## Đợt 2026-11-17 (#166, đợt 2 theo review): file dùng chung đổi lần nữa, AC của issue này không đổi

Lý do: #166 đợt 2 (cỡ mẫu `skill_count` của `skill_rate`, `mentioned` theo mọi cấp, `data.level`, prod chọn nguồn `stat`) sửa thêm `haido_core/domain/envelope.py` (cỡ mẫu của `skill_rate`, hook `check_against_meta`), `deploy/compose.prod.yml` (thêm `HAIDO_MARKET_SOURCE_SKILL_ROLES: stat`, giữ `HAIDO_MARKET_SOURCE_NEWCOMER_ROLES: stat`), `haido_api/fake_market.py`, `fixtures/fake_market.json`. `newcomer-roles` ở production vẫn đọc `stat`, không đổi; `test_gh146_*` không đổi.

- RED: không có, vì không có hành vi nào của issue này đổi. RED của #166 đợt 2 nằm ở `specs/166-hinh-ky-nang-theo-vai-tro/tdd.md`.
- GREEN (chạy thật, 2026-11-17): `uv run pytest -q` (Postgres thật, DB `fx166_test`, không skip) → 1538 passed; `cd web && npx vitest run` → 22 files, 298 passed; `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24` → 10 pass, 0 skip, 0 fail.

## Đợt #309 (2026-11-17): compose.prod đặt `stat` cho mọi nguồn

Lý do: `deploy/compose.prod.yml` thiếu `HAIDO_MARKET_SOURCE_SKILL_RATES` và `HAIDO_MARKET_SOURCE_LEARNING_PATH`, nên prod phục vụ số giả của hai phép này. #309 thêm hai dòng `stat` và test `tests/deploy/test_gh309_prod_khong_doc_du_lieu_gia.py` sinh từ `SOURCE_ENV`. Hành vi và AC của issue này không đổi; test cũ của nó vẫn xanh.

- RED: test mới của #309, `3 failed, 8 passed` (thiếu `skill_rates`, `learning_path`).
- GREEN: `tests/deploy` 75 passed.

## Đợt 2026-11-17 (#151, #106, #103): file dùng chung đổi, AC của issue này không đổi

Lý do: tỷ lệ kỹ năng thật (#151), phép 2 `select_cell` (#106) và ràng buộc lớp đọc (#103) sửa file mà issue này từng đụng:

  - `haido_api/stat_market.py` (thêm `skill_rates` thật, đọc `stat_skill_rates`);
  - `deploy/compose.prod.yml` (thêm `HAIDO_MARKET_SOURCE_SKILL_RATES: stat`);
  - `docs/api/envelope-meta.md` (mô tả bản thật của `skill-rates`);

Hành vi và AC của issue này không đổi: thay đổi chỉ thêm (phương thức `skill_rates` thật, trường `order` có mặc định, một biến môi trường ở prod, một đoạn tài liệu); `city_shares`, `newcomer_roles`, `learning_path`, `skill_roles` của `StatMarket` giữ nguyên. Chi tiết: `specs/151-ty-le-ky-nang-that/plan.md`.

- RED: không có, vì không có hành vi nào của issue này đổi; không test nào của issue này đổi kỳ vọng. RED của #151, #106, #103 nằm ở `specs/151-ty-le-ky-nang-that/tdd.md`, `specs/106-chon-o-quay-ve/tdd.md`, `specs/103-api-doc-ty-le-that/tdd.md`.
- GREEN (chạy thật, 2026-11-17): `uv run pytest -q` (Postgres thật, DB `fx151_test`, không skip) → 1580 passed; `cd web && npx vitest run` → 298 passed; `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24` → 10 pass, 0 skip, 0 fail.

Cập nhật sau review (đợt 2, 2026-11-17): trong `StatMarket` chỉ `skill_rates` đổi thêm (404 khi ô không có hàng tỷ lệ, `n_scanned` nhất quán, chữ nhãn); hành vi và AC của issue này vẫn không đổi. RED và GREEN: `specs/151-ty-le-ky-nang-that/tdd.md` đợt 2.

## Đợt #168 (2026-11-17): file dùng chung đổi, AC của issue này không đổi

Lý do: #168 cài `StatMarket.skill_roles` đọc `stat_skill_rates` (số thật cho `skill-roles`), sửa file mà issue này từng đụng: `deploy/compose.prod.yml`, `docs/api/envelope-meta.md`, `haido_api/stat_market.py`.
Hành vi và AC của issue này không đổi; thay đổi chỉ thêm phương thức `skill_roles` thật và chữ mô tả. RED, GREEN và mutation: `specs/168-ky-nang-vai-tro-that/tdd.md`.

## Đợt #102 (2026-11-19): θ có phiên bản, AC của issue này không đổi

Lý do: #102 đóng băng θ (`config/theta.toml`, `theta-1` = 0,3/0,1), thêm `snapshots.theta_version` (migration 0010) và `meta.thresholds.theta_version`, sửa file mà issue này từng đụng: `docs/api/envelope-meta.md`, `haido_api/stat_market.py`, `haido_core/domain/envelope.py`.
Giá trị θ không đổi nên số, nhóm và hành vi của issue này không đổi; test chỉ thêm `theta_version` vào ngưỡng hoặc đổi head migration mong đợi sang 0010. RED, GREEN và đột biến: `specs/102-dong-bang-theta/tdd.md`.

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
`fake_market.json`, route `posting-reads` và `posting-check`. Các file của issue này bị chạm: `deploy/compose.prod.yml`, `docs/api/envelope-meta.md`, `haido_api/fake_market.py`, `haido_api/stat_market.py`, `tests/api/test_fr37_newcomer_roles_stat.py`.

**Hành vi của issue này**: không đổi; không AC nào của #146 đúng khác đi. Mọi thay đổi chỉ cộng thêm (khóa nguồn mới, mục cấu hình mới, ô và hàng
fixture mới, hàng tài liệu mới, nguồn `posting_check` trong các lời gọi `create_app` của test).

**RED/GREEN**: RED (chạy thật): trả 13 file test cũ dựng create_app với năm nguồn về bản ở HEAD rồi chạy với code mới thì 109 failed, 54 lỗi, 32 passed (thiếu nguồn posting_check). GREEN: sau khi thêm nguồn và sửa các file, uv run pytest -q toàn bộ được 2029 passed (không còn test nào đỏ của issue này). Chi tiết ở specs/230-hinh-soi-tin/tdd.md.

## Đợt 2026-12-03 (#180, #181): thêm nguồn `city_detail`

Hành vi của issue này không đổi và các AC vẫn đúng. Các file chung bị sửa thêm cho route `city-detail` (xem `specs/180-chi-tiet-thanh-pho/`): `deploy/compose.prod.yml`, `docs/api/envelope-meta.md`, `haido_api/fake_market.py`, `haido_api/stat_market.py`, `haido_core/domain/envelope.py`, `tests/api/test_fr37_newcomer_roles_stat.py`. Kiểm lại bằng `uv run pytest -q` sau đợt review 2026-12-03: 2532 passed (chạy toàn bộ, kết quả ở `specs/180-chi-tiet-thanh-pho/tdd.md`), `ruff check .` sạch.

## Đợt #371 (2026-12-05)

Lý do: #371 (DEC-14) bỏ bước giảng viên rà soát nội dung lộ trình và sửa các file chung với issue này. Hành vi và AC của issue này không đổi. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt #234 (2026-12-05)

Lý do: `StatMarket.posting_check` có số thật; sửa chú thích và mô tả 503 ở file chung (`haido_api/stat_market.py`, `routes/market.py`, `market_source.py`, compose) và cổng FR-22. Hành vi và AC của issue này không đổi, nên không có RED mới. Toàn bộ test cũ vẫn xanh (kết quả ở `specs/234-soi-tin-that/tdd.md`).

## Đợt 2026-12-07 (#115, review fixes)

Lý do sửa: #115 sửa file mà issue này từng đụng: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/fake_market.py` (thêm `language_shares` cho bản giả); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`); `haido_core/domain/envelope.py` (thêm khóa `language_scanned` của `n_by_measure`). Hành vi và AC của issue này không đổi.

Test riêng của issue này (file do issue này thêm) không đổi, nên đợt này không có RED hay GREEN riêng của issue này. Các test đó chỉ được chạy lại trong lần chạy toàn bộ cuối đợt và xanh (số liệu ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`).

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`envelope-meta`, `fake_market.py`, `openapi.json`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-08 (#117)

Lý do sửa: #117 sửa file mà issue này từng đụng (file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`); `haido_core/domain/envelope.py` (`pair_share` là loại tỷ lệ có mẫu `skill_count`)). Hành vi và AC của issue này không đổi. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).

## Đợt 2026-12-08 (#118)

Lý do sửa: #118 sửa file mà issue này từng đụng: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`).

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.

## Đợt 2026-12-08 (#125)

Lý do: #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Không thêm test cho issue này. RED: không có (không đổi hành vi của issue này). GREEN: `uv run --frozen pytest -q tests` 2881 passed, 541 skipped (test Postgres bỏ qua vì không có DB); `check_gates.py` 10 pass.

- Đợt 2026-12-08 (#387, #388, #389): sửa `config/rules.toml`, `docs/api/openapi.json`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/stat_market.py`, `haido_core/domain/envelope.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).
