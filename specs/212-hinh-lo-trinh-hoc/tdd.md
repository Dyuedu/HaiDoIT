# TDD: Hình response của lộ trình học và dữ liệu giả

Theo `docs/templates/test-driven-tdd/test-driven-development.md`.

Mỗi test một hành vi. Test Python không mạng, chạy API qua `TestClient` với nguồn giả. Test web đọc fixture JSON và stub `fetch`.

Lệnh:

```text
HAIDO_TEST_DATABASE_URL=postgresql+psycopg://haido:haido_local@127.0.0.1:5433/haido_test uv run pytest -q
PYTHONHASHSEED=0 uv run pytest -q -m determinism   (và PYTHONHASHSEED=1)
cd web && npx vitest run tests/fr22-learning-path-fixture.test.ts
```

## Các hành vi

1. Hình response: đủ trường, chặng đánh số 1..k, 3 chặng trở lên, 12–16 kỹ năng, `rate` thuộc `data.cell_id`, link `https://`.
2. Thứ tự trong chặng theo FR-22; một chặng có cả cốt lõi và thường gặp; không kỹ năng nào đứng trước tổ tiên.
3. Kỹ năng nền tảng (FR-20); nhóm khớp θ của `thresholds`.
4. Tỷ lệ và nhóm của lộ trình bằng `skill-rates` cùng vai trò, cấp, ô (backend, data_engineer).
5. `have`: cờ, `have_on_path`, `path_size`, không đổi thứ tự, `current_stage`, `have_ignored`, mã trùng, `have` rỗng, trần 200 mã (201 là 422), mã sai định dạng và phần tử rỗng là 422, mặc định `level = entry`.
6. `not_ready` (qa, ai_ml ở cấp senior), quay về ô có `entry_cell_id` (data_engineer), backend không quay về, cấp khác là 404, vai trò lạ là 404, tham số sai là 422.
7. Tất định: cùng yêu cầu hai lần cho cùng body (`determinism`).
8. Dữ liệu giả: tập vai trò khớp config; mọi mã `skill-rates` và `learning-path` giả là snake_case và thuộc `skills_seed.json`; lời dẫn không số ngoài tên công nghệ, không `%`, không khuyên bỏ kỹ năng.
9. Nguồn: `FakeMarket` ném `UnknownCell` kèm ngày; `StatMarket` ném `UnknownCell`, không mở kết nối.
10. Validator `LearningPathData` từ chối 30 ca sai (rate khác ô, chặng không liền, sai thứ tự, mã lặp, tham chiếu lạ, kỹ năng ở chặng không sau, riêng công ty không nền tảng, đếm sai, `current_stage` sai, `not_ready` có chặng, trường lạ...).
11. Route có trong `SAMPLE_QUERY` và danh sách kiểm `display` của AD-17; `create_app` cần nguồn `learning_path`.
12. Fixture web giống hệt response (bốn fixture); web: kiểu, `learningPathUrl` (cắt ở 200 mã), `fetchLearningPath` (ok, lỗi, unreadable).

## RED (2026-11-12)

- `uv run pytest -q tests/api/test_fr22_learning_path.py` → 1 error lúc thu thập: `ModuleNotFoundError: No module named 'haido_api.schemas.learning_path'`.
- `uv run pytest -q tests --ignore=tests/api/test_fr22_learning_path.py` → 8 failed, 714 passed: `test_ad17_moi_route_tra_envelope` (route chưa có), ba ca `test_ad17_display_chi_do_suppression_for_quyet[/api/v1/learning-path]` (404) và bốn ca `test_ad17_fixture_web_khop_response_learning_path` (404 và thiếu fixture).
- `npx vitest run tests/fr22-learning-path-fixture.test.ts` → 1 file failed: không import được `@/lib/learning-path` và fixture.

## GREEN

Lần sửa đầu (schema, nguồn giả, route) còn hai lỗi do chính thiết kế, sửa rồi chạy lại:

- `Envelope` từ chối `stage`, `current_stage`, `have_on_path`, `path_size` vì AD-17 cấm số đứng riêng ngoài `Stat` (500 `invalid_response`, 12 error + 12 failed). Thêm dấu `Ordinal` ở `haido_core/domain/envelope.py` cho số thứ tự và số đếm của response; số liệu thị trường vẫn là `Stat`.
- Test trần 200 mã dùng danh sách mồi chỉ có 100 mã, và một regex hoa thường; sửa test.

Kết quả:

- `uv run pytest -q tests/api/test_fr22_learning_path.py` → 75 passed.
- `uv run pytest -q` (có Postgres) → 797 passed, không skip.
- `-m determinism` với `PYTHONHASHSEED=0` và `1` → 7 passed mỗi lượt.
- `uv run ruff check .` sạch; `check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11` → 8 pass, 2 skip, 0 fail.
- Web: `npx vitest run` → 159 passed (file mới 10 passed); `npm run lint` sạch; `npm run build` thành công.

## Đợt 2 — 2026-11-12 — sửa theo review

Lý do: review của #212 tìm 15 điểm (F1–F15). Đợt 1 giữ nguyên ở trên. Quy trình: viết test trước, chạy đỏ, sửa code, chạy xanh.

Lệnh (thêm so với đợt 1):

```text
HAIDO_TEST_DATABASE_URL=postgresql+psycopg://haido:haido_local@127.0.0.1:5433/haido_test uv run pytest -q --continue-on-collection-errors
cd web && npx vitest run tests/fr22-learning-path-fixture.test.ts
```

### Các hành vi thêm

1. F1: quét mọi vai trò của `config/rules.toml` × mọi `LevelCode`, có và không có `have`: chỉ 200 hoặc 404, mọi 200 giữ các điều kiện; `data_engineer` ở `senior` là 404 (trước là 500, `KeyError: 'git'`); bản giả chỉ ném `UnknownCell`.
2. F2: `cell_id` luôn thuộc vai trò đã chọn (FR-19); `data_engineer` entry: mọi `rate` `null_data`, `group = null`, `cell_id = vn.data_engineer`, nhãn nói 4, 22 và 30; `backend` intern quay về `vn.backend`, nhãn ghi số tin Mid trở lên và tỷ lệ tính từ `seniority_mix`; `skill-rates` cùng (vai trò, cấp) khớp lộ trình.
3. F3: `Ordinal` int được nhận, âm bị từ chối, `bool`, `float` bị chặn, kiểu ghép (`tuple[Ordinal, float]`, `list[Stat] | Ordinal`) không được miễn; danh sách trường `Ordinal` của mọi route bằng đúng 4 trường.
4. F4: mọi kỹ năng `core`/`common` của ô tỷ lệ có trên lộ trình; kỹ năng nhóm khác có `foundation_for` không rỗng.
5. F5: `foundation_for` bắc cầu (chuỗi hai bước A → B → C cho `foundation_for` của A chứa C) ở hàm thuần và ở validator; validator từ chối mã không đi tới được qua `prerequisite_for`, hoặc không thuộc `core`/`common`.
6. F6: `ai_ml` entry `not_ready` mà `skill-rates` trả 200; `qa` `not_ready` mà `skill-rates` trả 404; fixture web cho cả hai.
7. F7: một hàm kiểm lời dẫn ở `haido_core/vocab/prepared_text.py` (che tên công nghệ nguyên từ, mọi chữ số khác và `%` bị bắt), quét `blurb` và `resource.title` của mọi kỹ năng; lời dẫn không nói tần suất; tài nguyên không dùng host đã bỏ.
8. F8: `learningPathUrl` bỏ trùng giữ thứ tự gặp đầu, bỏ mã sai định dạng, rồi cắt 200; `fetchLearningPath` không thử lại với 422 `invalid_query`.
9. F9: 150 mã khác nhau cộng 51 mã lặp (201 mã thô) là 422; `have` lặp chỉ đọc cái cuối; mô tả OpenAPI nói điều đó và nói URL khoảng 8 KB.
10. F10: ví dụ FR-24 (Backend → Data Engineer, hồ sơ {java, sql, git}): `have_on_path = 2` trên 11, `java` ở `have_ignored`; fixture web `learning-path-data_engineer-have.json`.
11. F11: mọi `requires` của fixture là nút có thật và đồ thị không chu trình; `stage_numbers` ném `PathGraphError` (mã không có nút, chu trình, tự trỏ), đồ thị 3000 nút không vỡ stack.

### RED (2026-11-12)

- `uv run pytest -q --continue-on-collection-errors` → **23 failed, 803 passed, 3 errors lúc thu thập**:
  - 3 lỗi thu thập: `test_fr22_learning_path_graph.py` (`ImportError: cannot import name 'PathGraphError'`), `test_fr23_blurbs.py` và `test_fr23_prepared_text.py` (`ModuleNotFoundError: haido_core.vocab.prepared_text`).
  - `tests/domain/test_ad17_ordinal.py`: 5 failed (tuple có float, union với `Ordinal` mang `Stat` sai ô, `bool`, âm và float qua `_walk` đều lọt vì `_walk` bỏ cả trường hễ thấy `OrdinalRef`). Ba ca còn lại của file (int được nhận, âm bị từ chối ở schema, `cell_id` vẫn bị kiểm) xanh ngay: chống lùi.
  - `tests/api/test_fr22_learning_path_review.py`: 10 failed. Sáu ca do cùng một lỗi 500 `KeyError: 'git'` ở `data_engineer`/`senior` khi các test duyệt mọi cấp: hai lượt quét, `data_engineer` senior, `FakeMarket` ném `KeyError` thay vì `UnknownCell`, `cell_id` thuộc vai trò, và hai test nhóm-và-lộ-trình (F4) duyệt mọi ô. Ba ca khác: `skill_rates` của `data_engineer` entry trỏ `vn.all.entry` (sai vai trò), `linux` không bắc cầu (`foundation_for` chỉ có `docker`), mô tả `have` thiếu "cái cuối" và "8 KB".
  - `tests/api/test_fr22_learning_path.py`: 3 failed (`backend` intern 404; `data_engineer` entry vẫn `vn.all.entry` có số; ô `intern` chưa có).
  - `tests/api/test_ad17_routes.py`: 1 failed (`learning-path` intern 404). `tests/api/test_ad17_web_fixtures.py`: 3 failed (thiếu `learning-path-backend.intern.json`, `-data_engineer-have.json`, `-ai_ml.json`).
  - Test chặn danh sách trường `Ordinal` đầu tiên đỏ vì lỗi của chính test (`app.routes` của FastAPI mới chỉ có `_IncludedRouter`, không thấy `response_model`): sửa test để duyệt `market.router` và `skills.router`. Sau đó nó xanh ngay trên mã cũ vì tập trường hiện tại đúng bằng 4: đây là test khóa chống lùi, không phải RED.
  - Các test thêm khác xanh ngay trên mã cũ (chống lùi, không phải RED): F9 trần 201 mã thô và `have` lặp, F10 ví dụ FR-24, F11 fixture sạch, F6 `ai_ml`/`qa`. Test `test_fr23_*` chưa chạy được vì thiếu module.
- `npx vitest run tests/fr22-learning-path-fixture.test.ts` trên `web/lib/learning-path.ts` cũ → **2 failed, 13 passed** (bỏ trùng và mã sai định dạng; `retryable` của 422). Khi ba fixture mới chưa có: file lỗi ngay lúc import (`Failed to resolve import "./fixtures/learning-path-backend.intern.json"`), không chạy test nào.

### GREEN

- `uv run pytest -q` (có Postgres) → **862 passed**, không skip (mốc đợt 1: 797).
- `PYTHONHASHSEED=0` và `1` với `-m determinism` → 7 passed mỗi lượt.
- `uv run ruff check .` sạch; `ruff format --check` trên 15 file Python đã đổi: sạch.
- `check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11` → 8 pass, 2 skip (FR-22 chờ #139, FR-24 chờ #138), 0 fail. Cổng FR-24 (#138) chưa đổi; #138 nên dùng `haido_core/vocab/prepared_text.py`.
- Web: `npx vitest run` → 164 passed (file lộ trình: 15 passed, đợt 1 là 10); `npm run lint` sạch; `npm run build` thành công.
- Test cũ phải sửa vì khóa hành vi sai: `test_fr19_quay_ve_o_rong_van_giu_entry_cell_id` (đòi n >= 30 và mọi tỷ lệ `shown` cho `data_engineer`), khối `data_engineer` trong `web/tests/fr22-learning-path-fixture.test.ts`, bảng trong `docs/api/envelope-meta.md`, `test_fr20_ky_nang_nen_tang...` (đòi `foundation_for ⊆ prerequisite_for`).
- Link tài nguyên mới kiểm bằng `curl -sIL`: tất cả trả 200 ở đích cuối.

### Ghi chú F15 (lệch RED/GREEN của đợt 1)

Đợt 1 ghi ở RED "ba ca `test_ad17_display_chi_do_suppression_for_quyet[/api/v1/learning-path]`" nhưng bản cuối chỉ còn hai: ca thứ ba là `role=qa` `not_ready`, mà `not_ready` không có `Stat` nào để kiểm `display` nên ca đó bị bỏ khỏi danh sách yêu cầu (trong `_all_fixture_requests`) và `qa` chỉ còn được kiểm ở các test khác. Danh sách này đợt 2 là ba ca đủ mẫu hoặc null_data: `backend` entry, `backend` intern, `data_engineer` entry.

### Quyết định ở đợt 2 cần nhớ

- `foundation_for` rỗng khi nhóm bị ẩn (không biết nhóm của ai nên không ghi nền tảng); nhãn "Kỹ năng nền tảng" của `data_engineer` entry vì thế không hiện.
- `retryable` của lộ trình khác `city-shares`: 422 `invalid_query` cũng không thử lại (theo yêu cầu F8); `city-shares` chỉ loại `unknown_cell`. Không đổi `city-shares`.
- Tên công nghệ chỉ được che khi khớp nguyên từ; "Java 17 năm" vẫn qua vì "Java 17" là đúng một tên công nghệ. Số viết bằng chữ ngoài phạm vi.
- Tỷ lệ của `vn.backend` (157 tin) trong `fake_market.json` là số giả do đợt 2 đặt, nhóm theo θ.

## Đợt 3 — 2026-11-15 — gộp main, đưa spark/airflow/pandas trở lại

Lý do: gộp `origin/main` (64cc4b8, trước đó 30 commit: #280, #283, #284, #285, #145/#146/#147/#148, #290, #293, các sửa crawler) vào nhánh bằng một commit merge, không rebase. Từ #283 `haido_core/vocab/skills_seed.json` có 225 mã, gồm `spark`, `airflow`, `pandas` (đã kiểm), nên bản giả bỏ cách thay tạm của đợt 1.

### Xung đột (9) và cách giải

- `haido_api/stat_market.py`: giữ `newcomer_roles` thật và bảo vệ entry > n của main, giữ `learning_path` ném `UnknownCell` (chờ #216); docstring nêu cả hai.
- `haido_api/fake_market.py`: giữ `CitySharesData` có `years`, `years_unstated_cell_id` của #280; giữ `learning_path`, `_paths`, `_roles` của nhánh.
- `docs/api/envelope-meta.md`: dòng `NEWCOMER_ROLES` lấy bản của main (nguồn `stat`), giữ dòng `LEARNING_PATH`.
- `specs/144/plan.md`, `tdd.md`; `specs/163/plan.md`, `tasks.md`, `tdd.md`; `specs/205/tdd.md`: giữ cả hai bên, xếp lại các mục theo ngày (cùng ngày giữ thứ tự: bên nhánh trước). Không bỏ đợt nào.

### Sửa không có xung đột văn bản

- `create_app` đòi mọi khóa nguồn: thêm `"learning_path"` vào `tests/api/test_fr33_city_shares_years.py` (hai chỗ, #280), `tests/api/test_fr37_newcomer_roles_stat.py` (#145, #146, #148), `tests/steps/test_gh284_aggregate_vai_tro_moi.py` (#284). Tìm bằng `grep "create_app("`, không chạy RED riêng cho ba chỗ này; chỉ đổi dòng dựng app. Test `create_app({"city_shares": ...})` ở `test_ad17_routes.py` cố ý thiếu khóa nên giữ.
- `docs/api/openapi.json` sinh lại bằng `HAIDO_UPDATE_OPENAPI=1 uv run pytest -q tests/api`; `tests/api/test_ad17_web_fixtures.py` đỏ hai ca (`data_engineer` entry, có và không có `have`) sau khi thêm hai nút, nên sinh lại `web/tests/fixtures/learning-path-data_engineer.json` và `-have.json` từ response của `app`. Fixture city-shares và newcomer-roles tự gộp đã khớp, không sinh lại.
- 17 vai trò: bản giả coi mọi vai trò khác `backend` và `data_engineer` là `not_ready`. `test_fr22_vai_tro_cua_du_lieu_gia_khop_config` đã duyệt cả 17 ở `entry`; thêm `test_fr22_moi_vai_tro_cua_config_nhan_moi_cap_cua_config` (17 vai trò x 8 cấp của `level_options`, mọi vai trò ngoài hai vai trò sẵn sàng phải `not_ready`, `stages = []`, `entry_cell_id` đúng).

### Đưa spark, airflow, pandas trở lại

- `fake_market.json` `skill_rates`: `ai_ml/entry` dùng lại `pandas` (0,351, core) và `spark` (0,122, common) thay `data_analysis`, `deep_learning`; `data_engineer/senior` dùng lại `spark` (0,833) và `airflow` (0,5) thay `databricks`, `etl`, xếp lại theo chữ cái như bản gốc; `data_engineer/entry` (null_data) thêm `airflow` và `spark` để lộ trình và `/skill-rates` vẫn bằng nhau.
- `fake_learning_path.json` `data_engineer`: thêm `spark` và `airflow`, mỗi nút `requires` `python`, `sql` (chặng 2), có lời dẫn qua `prepared_text.py` (không số, không `%`, không nói tần suất) và một tài nguyên chính thức miễn phí. Lộ trình từ 11 lên 13 nút.
- Link kiểm bằng `curl -sIL` (HTTP 200 ở đích cuối): `https://spark.apache.org/docs/latest/quick-start.html`; `https://airflow.apache.org/docs/apache-airflow/stable/tutorial/pipeline.html`; `etl` đổi từ hướng dẫn Airflow sang `https://en.wikipedia.org/wiki/Extract,_transform,_load` (trung lập với nhà cung cấp, không thuộc host hay tiền tố đã bỏ).

### Test pin số đếm hoặc mã, sửa theo giá trị thật (không nới)

- RED (chạy thật sau khi sửa fixture, trước khi sửa test): `uv run pytest -q -x -k "not web_fixtures"` → 1 failed, 247 passed: `test_fr24_doi_tu_backend_sang_data_engineer_giao_cua_ho_so_voi_lo_trinh` (`13 == 11`); `HAIDO_UPDATE_OPENAPI=1 uv run pytest -q tests/api` → 2 failed, 338 passed: hai ca `test_ad17_fixture_web_khop_response_learning_path[data_engineer-entry-...]` (fixture web cũ); `npm run test` → 1 failed, 220 passed: `fr22-learning-path-fixture.test.ts` ví dụ FR-24 (`expected 13 to be 11`).
- Sửa: `test_fr24_...` và `web/tests/fr22-learning-path-fixture.test.ts` từ "2 trên 11" thành "2 trên 13" (`have_on_path = 2` không đổi: `sql`, `git`; `java` vẫn ở `have_ignored`); sinh lại hai fixture web.
- GREEN: `uv run pytest -q` (Postgres 5433, không skip) → 1113 passed; `-m determinism` với `PYTHONHASHSEED=0` và `1` → 7 passed mỗi lượt; `uv run ruff check .` sạch; `check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11` → 8 pass, 2 skip (hoãn), 0 fail; web `npm run lint` sạch, `npm run test` → 221 passed (15 file), `npm run build` qua.

## Đợt 4 (2026-11-16, #149): fixture có `skill_rates` cho mọi vai trò

Lý do: #149 thêm `skill_rates[role].entry` và `.all` cho mọi vai trò vào `haido_api/fixtures/fake_market.json` (chỉ thêm, không sửa mục cũ), và `skill-rates` kiểm `level`, nhận `have`. Lộ trình đọc chung `skill_rates`, nên hai chỗ test dựa vào việc fixture *thiếu* ô phải đổi. Hai AC của #212 vẫn đúng.

- RED: `uv run pytest tests/api -q` sau khi thêm fixture → `test_ad17_cap_khac_cua_vai_tro_san_sang_la_404_nhu_skill_rates` (backend · `all` giờ 200) và `test_fr22_ai_ml_entry_not_ready_nhung_co_skill_rates_de_mo_ho_so` (`qa` · `entry` giờ có `skill-rates`) đỏ.
- Sửa test: dùng `lead` thay `all`, và `qa` · `senior` thay `qa` · `entry`, kèm chú thích. Mã lộ trình không đổi; thứ tự và nhóm của `backend`, `data_engineer` không đổi (các fixture `web/tests/fixtures/learning-path-*.json` vẫn khớp).
- GREEN: `uv run pytest tests/api -q` → 379 passed, 74 skipped.

## Đợt 5 (2026-11-16, review #138): `prepared_text.py` chuẩn hóa NFKC

Lý do: review #138 chỉ ra `prepared_text_problems` bỏ lọt `％` toàn chiều, `²`, `①`, và "phần trăm" khi viết hai dấu cách, NBSP, xuống dòng, dạng NFD (hàm giờ được cổng CI FR-24 gọi, nên lọt ở đây là lọt ở CI). Hai AC của #212 không đổi; AC 3 chỉ chặt hơn. `TECH_NAMES` không nới: vẫn khớp nguyên từ, thất bại theo hướng chặt.

- Lệnh: `uv run pytest -q tests/core/test_fr23_prepared_text.py`.
- RED (chạy thật trước khi sửa code): 10 failed, 26 passed trong file này. Hai ca `％`; hai ca `²` và `①` (không phải `\d` nên không tính); sáu ca "phần trăm" (hai dấu cách, NBSP, xuống dòng, tab và CRLF, hai ca NFD). Ca viết hoa, chữ số toàn chiều `１２` và "Java 17," / "(HTML5)" đã xanh sẵn.
- Sửa: `unicodedata.normalize("NFKC", ...)` trong `prepared_text_problems` và `digits_outside_tech`; `phần\s+trăm` trên `casefold()`.
- GREEN: 37 passed trong file (một ca thêm sau kiểm đột biến: `digits_outside_tech` tự chuẩn hóa, mất chuẩn hóa ở đó thì xanh oan nên thêm `test_fr23_digits_outside_tech_cung_chuan_hoa_nfkc`, đỏ khi bỏ NFKC trong hàm đó). Chi tiết đột biến và toàn bộ test xem `specs/138-cong-loi-dan-khong-so/tdd.md` đợt 2.

## Đợt 2026-11-17 (#166): file dùng chung đổi, hành vi của issue này không đổi

Lý do: #166 (hình response `skill-roles`) sửa file mà issue này từng đụng: `haido_api/market_source.py`, `fake_market.py`, `stat_market.py`, `routes/market.py`, `schemas/market.py`, `fixtures/fake_market.json` (chỉ thêm mục `skill_roles`), `docs/api/*`, `tests/api/test_ad17_routes.py`, `test_ad17_web_fixtures.py`, `test_dat20_stat_market.py`, `tests/steps/test_dat20_api_end_to_end.py`. Thay đổi: thêm phép thứ năm `skill_roles`; `learning_path` và `skill_rates` giả không đổi.

- RED: không có, vì không có hành vi nào của issue này đổi; không test nào của issue này đổi kỳ vọng. RED của #166 nằm ở `specs/166-hinh-ky-nang-theo-vai-tro/tdd.md`.
- GREEN (chạy thật, 2026-11-17): `uv run pytest -q` (Postgres thật, DB `t166_test`) → 1510 passed, không skip; `cd web && npx vitest run` → 22 files, 293 passed; `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24` → 10 pass, 0 skip, 0 fail.

## Đợt 2026-11-17 (#166, đợt 2 theo review): file dùng chung đổi lần nữa, AC của issue này không đổi

Lý do: #166 đợt 2 (cỡ mẫu `skill_count` của `skill_rate`, `mentioned` theo mọi cấp, `data.level`, prod chọn nguồn `stat`) sửa thêm `haido_core/domain/envelope.py` (cỡ mẫu của `skill_rate`, hook `check_against_meta`), `haido_api/fake_market.py`, `fixtures/fake_market.json`, `schemas/market.py`, `routes/market.py`. `learning-path` kiểm `display` của `skill_rate` theo `skill_count`; ô `vn.game.entry` không nằm trong lộ trình giả nào, nên response không đổi.

- RED: không có, vì không có hành vi nào của issue này đổi. RED của #166 đợt 2 nằm ở `specs/166-hinh-ky-nang-theo-vai-tro/tdd.md`.
- GREEN (chạy thật, 2026-11-17): `uv run pytest -q` (Postgres thật, DB `fx166_test`, không skip) → 1538 passed; `cd web && npx vitest run` → 22 files, 298 passed; `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24` → 10 pass, 0 skip, 0 fail.

## Đợt 2026-11-17 (#151, #106, #103): file dùng chung đổi, AC của issue này không đổi

Lý do: tỷ lệ kỹ năng thật (#151), phép 2 `select_cell` (#106) và ràng buộc lớp đọc (#103) sửa file mà issue này từng đụng:

  - `haido_api/stat_market.py` (thêm `skill_rates` thật, đọc `stat_skill_rates`);
  - `docs/api/envelope-meta.md` (mô tả bản thật của `skill-rates`);

AC của issue này không đổi, nói cụ thể như sau:

- Bản giả: `learning-path` giả và `skill-rates` giả vẫn khớp nhau (test của #212 dùng `FakeMarket` cho cả hai); #151 không sửa `fake_market.py`.
- `StatMarket`: `learning_path` và `skill_roles` giữ nguyên (`UnknownCell`); thay đổi ở `StatMarket` chỉ là phương thức `skill_rates` thật, trường `order` có mặc định, một biến môi trường `skill_rates` ở prod và một đoạn tài liệu.
- Production: `learning-path` được đặt sang `stat` bởi #309 (PR #310, nhánh `gh-309-prod-khong-doc-du-lieu-gia`) và trả 404 cho tới khi có #216, nên prod không bao giờ hiện số lộ trình lệch với `skill-rates` thật. Nhánh này không sửa dòng `learning_path` của `deploy/compose.prod.yml` (#309 làm; hai nhánh sẽ xung đột chỗ đó khi hợp nhất).
- Ràng buộc cho #216: lộ trình thật phải đọc tỷ lệ kỹ năng qua cùng đường `StatMarket` (ô do phép 2 chọn theo `n_scanned`, nhóm bằng phép 4), không dựng đường tính riêng.

Chi tiết: `specs/151-ty-le-ky-nang-that/plan.md`.

- RED: không có, vì không có hành vi nào của issue này đổi; không test nào của issue này đổi kỳ vọng. RED của #151, #106, #103 nằm ở `specs/151-ty-le-ky-nang-that/tdd.md`, `specs/106-chon-o-quay-ve/tdd.md`, `specs/103-api-doc-ty-le-that/tdd.md`.
- GREEN (chạy thật, 2026-11-17): `uv run pytest -q` (Postgres thật, DB `fx151_test`, không skip) → 1580 passed; `cd web && npx vitest run` → 298 passed; `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24` → 10 pass, 0 skip, 0 fail.

Cập nhật sau review (đợt 2, 2026-11-17): trong `StatMarket` chỉ `skill_rates` đổi thêm (404 khi ô không có hàng tỷ lệ, `n_scanned` nhất quán, chữ nhãn); hành vi và AC của issue này vẫn không đổi. RED và GREEN: `specs/151-ty-le-ky-nang-that/tdd.md` đợt 2.

## Đợt #168 (2026-11-17): file dùng chung đổi, AC của issue này không đổi

Lý do: #168 cài `StatMarket.skill_roles` đọc `stat_skill_rates` (số thật cho `skill-roles`), sửa file mà issue này từng đụng: `docs/api/envelope-meta.md`, `haido_api/stat_market.py`.
Hành vi và AC của issue này không đổi; thay đổi chỉ thêm phương thức `skill_roles` thật và chữ mô tả. RED, GREEN và mutation: `specs/168-ky-nang-vai-tro-that/tdd.md`.

## Đợt #102 (2026-11-19): θ có phiên bản, AC của issue này không đổi

Lý do: #102 đóng băng θ (`config/theta.toml`, `theta-1` = 0,3/0,1), thêm `snapshots.theta_version` (migration 0010) và `meta.thresholds.theta_version`, sửa file mà issue này từng đụng: `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fixtures/fake_market.json`, `haido_api/stat_market.py`, `haido_core/domain/envelope.py`, `tests/api/test_dat20_stat_market.py`, `tests/api/test_fr33_city_shares_level.py`, `tests/domain/test_ad17_ordinal.py`.
Giá trị θ không đổi nên số, nhóm và hành vi của issue này không đổi; test chỉ thêm `theta_version` vào ngưỡng hoặc đổi head migration mong đợi sang 0010. RED, GREEN và đột biến: `specs/102-dong-bang-theta/tdd.md`.

## Đợt #327, #328 (2026-11-19): thêm route toàn cảnh thị trường, AC của issue này không đổi

Lý do: #327 và #328 thêm `GET /api/v1/market-overview` và sửa file mà issue này từng đụng (`haido_api/schemas/market.py`, `fake_market.py`, `market_source.py`, `routes/market.py`, `stat_market.py`, `fixtures/fake_market.json`, `docs/api/envelope-meta.md`, `tests/api/test_ad17_routes.py`). Thay đổi chỉ thêm: schema, phương thức, route, một mục fixture, một dòng `SAMPLE_QUERY`; route cũ và số của chúng không đổi.

- RED và GREEN: `specs/327-tong-quan-thi-truong-api/tdd.md`. `uv run pytest -q` → 1336 passed, 304 skipped.

## Đợt #217 (2026-11-25): web kiểm envelope chặt hơn

Lý do: màn lộ trình (#217) đọc từng kỹ năng và đưa link tài liệu vào `href`. Envelope sai hợp đồng, link không phải https, hay của vai trò hoặc cấp khác là "không đọc được". Hình response, fixture và AC không đổi; `fr22-learning-path-fixture.test.ts` xanh, không sửa.

RED và GREEN: `specs/217-man-lo-trinh/tdd.md` (`npx vitest run` → 432 passed).

## Đợt B của #217 (2026-11-25): chặng là chủ đề, có chặng chọn một

Lý do: màn kiểu roadmap.sh cần tên chủ đề và cụm lựa chọn; API trước đó chỉ có số chặng.

- RED: `test_fr22_learning_path.py`, `_graph.py`, `_draft.py`, `_review.py` → 14 failed, 85 passed, 2 errors (`Topic`, `topic_stages`, `DRAFT_FIXTURE` chưa có; schema từ chối `title`, `choose_one`).
- Sau khi viết schema còn 12 failed: hai helper dựng chặng trong `test_fr22_learning_path.py` chưa có `title`; sửa helper, không đổi kỳ vọng.
- GREEN và kết quả cuối: `specs/217-man-lo-trinh/tdd.md` đợt 4.

## Đợt #216 (2026-11-25): lộ trình thật trong StatMarket

Lý do: nguồn `stat` hết 404 cố định; test 404 đó bị thay bằng `test_fr22_learning_path_stat.py`. Hình response không đổi.

RED và GREEN: `specs/216-lo-trinh-that/tdd.md`.

## Đợt sửa 2026-11-27 (#230, hình tin dán "Soi tin")

**Vì sao sửa**: #230 thêm nguồn `posting_check` vào `SOURCE_ENV`, bảng `[posting_match]` vào `config/rules.toml`, ô `vn.backend.junior` vào
`fake_market.json`, route `posting-reads` và `posting-check`. Các file của issue này bị chạm: `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/market_source.py`, `haido_api/routes/market.py`, `haido_api/stat_market.py`, `tests/api/test_ad17_ordinal_allowlist.py`, `tests/api/test_ad17_routes.py`, `tests/api/test_ad17_web_fixtures.py`, `tests/api/test_dat20_stat_market.py`, `tests/api/test_fr33_city_shares_level.py`, `tests/api/test_fr33_city_shares_years.py`, `tests/api/test_fr37_newcomer_roles_stat.py`, `tests/steps/test_dat20_api_end_to_end.py`, `tests/steps/test_gh284_aggregate_vai_tro_moi.py`.

**Hành vi của issue này**: không AC nào của #212 đúng khác đi, nhưng **một hành vi của bản giả đổi**: `GET /api/v1/learning-path?role=backend&level=junior` (và `skill-rates` của #149 cho cùng cấp) trên bản giả nay trả **200** (ô `vn.backend.junior` mới trong `fake_market.json`, n = 32, đủ mẫu), trước đó 404 `unknown_cell`; `intern` vẫn quay về `vn.backend` (200, không đổi); các cấp khác không có ô (`fresher`, `mid`, `senior`...) vẫn 404. Phần còn lại chỉ cộng thêm (khóa nguồn mới, mục cấu hình mới, hàng fixture mới, hàng tài liệu mới, nguồn `posting_check` trong các lời gọi `create_app` của test). Vòng review 2026-11-27 của #230 không đổi thêm hành vi nào của issue này.

**RED/GREEN**: RED (chạy thật): trả 13 file test cũ dựng create_app với năm nguồn về bản ở HEAD rồi chạy với code mới thì 109 failed, 54 lỗi, 32 passed (thiếu nguồn posting_check). GREEN: sau khi thêm nguồn và sửa các file, uv run pytest -q toàn bộ được 2029 passed (không còn test nào đỏ của issue này). Chi tiết ở specs/230-hinh-soi-tin/tdd.md.

## Đợt sửa 2026-12-01 (#213, thứ tự lộ trình qua phép 8)

**Vì sao sửa**: #213 bỏ `order_key` và cho `build_stages`, validator `LearningPathData` và `advisor_service` gọi phép 8 `order_path`. Hành vi của issue này không đổi (thứ tự trong chặng vẫn theo FR-22, không AC nào đúng khác đi, hình response giữ nguyên). RED/GREEN: không có test cũ nào đỏ; test mới ở `specs/213-thu-tu-lo-trinh/tdd.md`.

## Đợt 2026-12-03 (#180, #181): thêm nguồn `city_detail`

Hành vi của issue này không đổi và các AC vẫn đúng. Các file chung bị sửa thêm cho route `city-detail` (xem `specs/180-chi-tiet-thanh-pho/`): `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/market_source.py`, `haido_api/routes/market.py`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `haido_core/domain/envelope.py`, `tests/api/test_ad17_routes.py`, `tests/api/test_ad17_web_fixtures.py`, `tests/api/test_dat20_stat_market.py`, `tests/api/test_fr33_city_shares_level.py`, `tests/api/test_fr33_city_shares_years.py`, `tests/api/test_fr37_newcomer_roles_stat.py`, `tests/steps/test_dat20_api_end_to_end.py`, `tests/steps/test_gh284_aggregate_vai_tro_moi.py`. Kiểm lại bằng `uv run pytest -q` sau đợt review 2026-12-03: 2532 passed (chạy toàn bộ, kết quả ở `specs/180-chi-tiet-thanh-pho/tdd.md`), `ruff check .` sạch.

## Đợt #371 (2026-12-05)

Lý do: DEC-14 (người dùng quyết định 2026-12-05) bỏ bước giảng viên rà soát. Chỉ đổi chữ "đã rà soát" ở docstring và tài liệu; hình response và hành vi không đổi.

RED: 29 failed, 240 passed. GREEN: 269 passed trong cùng lệnh; xem `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt #234 (2026-12-05)

Lý do: `StatMarket.posting_check` có số thật; sửa chú thích và mô tả 503 ở file chung (`haido_api/stat_market.py`, `routes/market.py`, `market_source.py`, compose) và cổng FR-22. Hành vi và AC của issue này không đổi, nên không có RED mới. Toàn bộ test cũ vẫn xanh (kết quả ở `specs/234-soi-tin-that/tdd.md`).

## Đợt 2026-12-07 (#115, review fixes)

Lý do sửa: #115 sửa file mà issue này từng đụng: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/fake_market.py` (thêm `language_shares` cho bản giả); `haido_api/fixtures/fake_market.json` (thêm khối `language_shares`); `haido_api/market_source.py` (thêm phương thức `language_shares` vào giao diện); `haido_api/routes/market.py` (thêm route `/language-shares`); `haido_api/schemas/market.py` (thêm schema ngoại ngữ); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`); `haido_core/domain/envelope.py` (thêm khóa `language_scanned` của `n_by_measure`). Hành vi và AC của issue này không đổi.

Test riêng của issue này (file do issue này thêm) đổi:

- `tests/api/test_ad17_ordinal_allowlist.py`: thêm các trường Ordinal của ngoại ngữ (`LanguageBucket.count`, `LanguageSharesData.n`, `LanguageSharesData.n_entry`) vào allowlist; chạy bản cũ trên code mới: 1 đỏ (ba trường Ordinal mới chưa nằm trong allowlist).

RED: là các số đỏ ở trên, đo ngày 2026-12-07 bằng cách chạy bản test cũ (lấy từ HEAD) trên code mới; không test nào đỏ vì hành vi của issue này đổi. GREEN: bản test hiện hành xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`).

Test dùng chung mà issue này từng đụng và #115 đổi (RED/GREEN của chúng ghi ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`, không tính cho issue này): `tests/api/test_ad17_routes.py`; `tests/api/test_ad17_web_fixtures.py`.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do sửa: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121.

Lệnh: `uv run pytest -q tests/api/test_gh121_tai_lieu_lo_trinh.py tests/api/test_gh371_noi_dung_lo_trinh.py tests/api/test_fr22_learning_path.py tests/api/test_fr22_learning_path_graph.py tests/api/test_fr23_blurbs.py tests/api/test_gh213_order_path.py tests/api/test_gh371_lo_trinh_demo.py tests/tools/test_fr24_loi_dan_khong_so.py` (Postgres thử trên cổng 5433) và `npx vitest run tests/gh121-tai-lieu-lo-trinh.test.tsx tests/fr22-lo-trinh-hoc.test.tsx tests/fr22-learning-path-fixture.test.ts tests/advisor-cv-roadmap.test.tsx` trong `web/`.

Hành vi (test nằm trong tên): nạp `resources` và mọi luật kiểm; `resource_domains` và khớp tên miền phụ, không khớp đuôi chuỗi; schema `PathResource.kind/cost`, `PathSkill.resources`, `LearningPathData.not_on_path`; thứ tự và ô ẩn của `not_on_path` ở `ready()`, bản giả và so với `skill-rates`; web gom nhóm, nhãn, câu, kiểm hợp đồng.

RED (chạy thật 2026-12-07, test mới và test cũ đã sửa sang hình mới, trên code chưa sửa): Python 103 failed, 222 passed trong 8 file (gồm 35 trong file mới: các ca "từ chối" đỏ vì mã cũ cũng ném `ValueError` nên một số xanh sớm; ca nhận hợp lệ, schema, `not_on_path`, bản giả đều đỏ). Web 46 failed, 47 passed trong 4 file (đỏ vì fixture mới có `resources` mà web cũ đòi `resource`, và chưa có nhóm, nhãn, câu).

GREEN (đo ngày 2026-12-07, sửa lại cho đúng): cùng lệnh, file mới `test_gh121_tai_lieu_lo_trinh.py` 85 passed; web `npx vitest run` 700 passed (55 file). File nội dung `haido_api/content/learning_path.json` ĐÃ được viết lại trong thay đổi này (bản ghi trước đó nói là chưa viết lại là sai): thêm `resource_domains`, `resources` trên mọi nút và 42 nút mới (34 của backend, 8 của data_engineer) chọn từ tỷ lệ kỹ năng theo cấp của snapshot prod 2026-12-07. Cả bộ chạy trên đúng file thật, không còn bản chuyển tạm: `uv run pytest -q tests/api` 1403 passed, `uv run pytest -q --ignore=tests/api` 1596 passed, web `npx vitest run` 700 passed (số đo trước các sửa review ghi ở `specs/371-noi-dung-lo-trinh/tdd.md`, đợt 2026-12-07 sửa review). Nói rõ về các ca "từ chối": các ca `load_paths` từ chối và `PathSkill` từ chối đã xanh trước khi đổi code, vì mã cũ từ chối hình mới bằng lý do khác (khóa lạ `resources`, thiếu `resource`), nên chúng chưa chứng minh luật mới; chỉ các ca nhận hợp lệ, schema nhận, `not_on_path` và bản giả đỏ vì đúng hành vi mới.

## Đợt 2026-12-08 (#117)

Lý do sửa: #117 sửa file mà issue này từng đụng (file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `skill_pairs` và cập nhật `_note`); `haido_api/market_source.py` (thêm phương thức `skill_pairs` vào giao diện); `haido_api/routes/market.py` (thêm route `/skill-pairs`); `haido_api/schemas/market.py` (thêm schema `SkillPairsData`); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`); `haido_core/domain/envelope.py` (`pair_share` là loại tỷ lệ có mẫu `skill_count`) | file test: `tests/api/test_ad17_ordinal_allowlist.py` (thêm `SkillPair.count`, `SkillPairsData.n`, `SkillPairsData.n_entry` vào danh sách Ordinal); `tests/api/test_ad17_routes.py` (thêm `/api/v1/skill-pairs` vào danh sách route và mẫu cỡ riêng của `pair_share`)). Hành vi và AC của issue này không đổi. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).


## Đợt 2026-12-08 (#117, fixture web)

Lý do sửa: #117 thêm bốn ca `skill-pairs` vào `tests/api/test_ad17_web_fixtures.py` (thêm bốn ca `skill-pairs` so fixture của web với response của API giả; các ca cũ không đổi). Hành vi và AC của issue này không đổi; các ca cũ của file vẫn xanh (`uv run pytest -q tests/api/test_ad17_web_fixtures.py`: 53 passed). RED của bốn ca mới: 4 failed khi chưa có file fixture khớp (ghi ở `specs/117-ky-nang-di-cung/tdd.md`).

## Đợt 2026-12-08 (#118)

Lý do sửa: #118 sửa file mà issue này từng đụng: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `level_ladder`); `haido_api/market_source.py` (thêm phương thức `level_ladder` vào giao diện); `haido_api/routes/market.py` (thêm route `/level-ladder`); `haido_api/schemas/market.py` (thêm schema `LevelLadderData` và `RISE_LIMIT`); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`); `tests/api/test_ad17_ordinal_allowlist.py` (thêm `LadderLevel.count`, `LadderLevel.n_scanned`, `LevelLadderData.n_total`); `tests/api/test_ad17_routes.py` (thêm `/api/v1/level-ladder` vào danh sách route và yêu cầu AD-17); `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `level-ladder`; các ca cũ không đổi). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`).

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json`, `haido_api/schemas/market.py` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `haido_api/advisor_service.py`: lần chờ mô hình bị chặn trong hạn tổng 15 giây (`model_wait_seconds`) và ghi log `advisor_roadmap_elapsed_ms` không kèm chữ CV.

Hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/196-doc-cv-phat-hien-scan/tdd.md`, `specs/203-tien-trinh-cv/tdd.md`, `specs/204-kiem-thu-cv-rieng-tu/tdd.md`.

## Đợt 2026-12-08 (#108, #197)

Đợt này sửa file mà issue này từng đụng: `haido_core/extract/advisor.py`: câu trả lời của mô hình có chữ số ngoài tên công nghệ, `%`, từ cấm của #108 AC3 hoặc mảnh system prompt bị bỏ cả câu (auto rơi về bộ dựng thị trường, llm ném `AdvisorGenerationError`) thay vì được viết lại; `RawAdvisorPlan` thêm `vocab_version`, `input_tokens`, `output_tokens`; `haido_api/schemas/learning_path.py`: `ExtractTrace` thêm `vocab_version` (mặc định `seed_version()`), `input_tokens`, `output_tokens` (mặc định `null`). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. RED/GREEN: `specs/108-cong-va-ngan-sach-mo-hinh/tdd.md`.

## Đợt 2026-12-08 (#139 AC2)

Lý do: cổng FR-22 mở rộng sang tín hiệu và câu nhận định, `deferred.json` bỏ mục `FR-22`. Không đổi hành vi hay AC của issue này, nên không có RED mới. RED/GREEN: `specs/139-cong-tat-dinh-lo-trinh/tdd.md`, đợt 2026-12-08; `check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt 2026-12-08 (#125)

Lý do: #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `posting-check`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Không thêm test cho issue này. RED: không có (không đổi hành vi của issue này). GREEN: `uv run --frozen pytest -q tests` 2881 passed, 541 skipped (test Postgres bỏ qua vì không có DB); `check_gates.py` 10 pass.

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `config/rules.toml`, `docs/api/openapi.json`, `docs/api/envelope-meta.md`, `tests/api/test_ad17_ordinal_allowlist.py` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `haido_core/domain/envelope.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).
