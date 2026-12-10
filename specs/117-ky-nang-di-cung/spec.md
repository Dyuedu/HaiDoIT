# Feature Specification: Kỹ năng hay đi cùng nhau theo vai trò

**Feature Branch**: `gh-117-ky-nang-di-cung`

**Created**: 2026-12-08

**Status**: Đợt 2026-12-10 (#132): câu dẫn bỏ số, số tin sang ô số riêng; AC không đổi. Implemented, chờ merge (2026-12-08). Phần Python đã chạy với Postgres thật, xem `tdd.md`; phần web do tác nhân web làm, kết quả ở mục "Web" của `tdd.md`. Đợt 2026-12-08 sửa review: chọn cùng snapshot với `skill-rates`, kiểm `n_scanned` khớp, bỏ mã ngoài từ vựng, web chọn kỹ năng khác kỹ năng lọc, tên truy cập của liên kết "Hay đi cùng", fixture sinh từ API giả, mã trong tên test; AC1 đến AC3 của #117 không đổi. Đợt 2026-12-08 (#118): #118 sửa 13 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/envelope.py`, `haido_core/steps/aggregate.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#117](https://github.com/Dyuedu/HaiDoIT/issues/117) (story US-A8) và các task [#184](https://github.com/Dyuedu/HaiDoIT/issues/184) (hình dạng response và dữ liệu giả), [#185](https://github.com/Dyuedu/HaiDoIT/issues/185) (đếm), [#186](https://github.com/Dyuedu/HaiDoIT/issues/186) (màn hình), [#187](https://github.com/Dyuedu/HaiDoIT/issues/187) (kiểm thử).

## Bối cảnh

Sinh viên đang xem hồ sơ kỹ năng của một vai trò và muốn biết kỹ năng nào hay nằm cùng một tin với kỹ năng nào ("học Java thì thường kèm Spring Boot, SQL"). Họ mở một màn liệt kê các cặp kỹ năng, kèm tỷ trọng tin entry-level có cả hai; từ một kỹ năng trên hồ sơ kỹ năng họ mở màn đó đã lọc sẵn theo kỹ năng ấy.

## Quyết định (planner chốt, 2026-12-08)

1. **Dân số là ô entry toàn quốc của vai trò**: `vn.<role>.entry`, số năm `any`, cùng ô với tỷ trọng ngoại ngữ (#115) và `skill-roles` (#113). Không có tham số cấp bậc: người dùng là sinh viên. Vai trò `all` không phải vai trò nên không có cặp (route từ chối `role=all` bằng 422).
2. **Quy tắc hợp và mẫu số đúng như `skill_rates`** (`haido_core/domain/skill_rates.py`): một cụm có kỹ năng X khi BẤT KỲ tin nào của cụm khớp ô và đã quét nhắc X; cụm đếm một lần. Mẫu số là số cụm đã quét (`n_scanned`), bằng `n_scanned` của `stat_skill_rates` ở cùng ô entry. Chỉ mã trong từ vựng.
3. **Cặp (a, b) có `a < b`** theo thứ tự mã. `n_both` là số cụm đã quét có cả hai; `share = n_both / n_scanned`.
4. **Ngưỡng**: `min_sample` của `display_policy` (30), tính trên `n_scanned`. Vai trò có `n_scanned` dưới ngưỡng không có hàng nào trong `stat_skill_pairs` (quyết bằng `suppression_for(PAIR_SHARE, ...)`, nơi duy nhất so với ngưỡng); API trả `not_enough_data` với `n` lấy từ `stat_skill_rates` của ô entry, `pairs` rỗng.
5. **Lưu thưa**: chỉ cặp có `n_both >= 1`. Hệ quả: `status = ok` mà `pairs` rỗng là hợp lệ (vai trò đủ mẫu nhưng chưa thấy cặp nào, hoặc kỹ năng đã lọc không đi cùng kỹ năng nào).
6. **Không phải phép của `REGISTRY.md`**: bảng này không có ô thống kê mới, chỉ đếm trên dân số của ô entry đã có. `REGISTRY.md` không đổi. Có kind mới `pair_share` ở `display_policy`/`envelope` (mẫu số là `n_by_measure.skill_count`, như `skill_rate`).
7. **API**: `GET /api/v1/skill-pairs?role=<RoleCode>[&skill=<mã>]`, cùng nguồn với `skill-rates` (không thêm biến môi trường). Tối đa 10 cặp (`PAIR_LIMIT`), theo `count` giảm dần rồi `(skills[0].code, skills[1].code)` tăng dần. Có `skill` thì chỉ trả cặp có kỹ năng đó và nó luôn là `skills[0]`. Tên kỹ năng là `name_vi` của bộ từ vựng.
8. **Dữ liệu giả dùng chung `build_skill_pairs` với bản thật** (`haido_api/skill_pairs.py`), nên cùng thứ tự, giới hạn, bộ lọc, ngưỡng.
9. **Web** (tác nhân web làm): trang `/ky-nang-di-cung?role=<role>[&skill=<mã>]`; hồ sơ kỹ năng có liên kết "Xem kỹ năng hay đi cùng nhau" cho vai trò và "Hay đi cùng" trên mỗi dòng kỹ năng.
10. **Tham số lạ**: giống `language-shares` và `skill-roles`, route không từ chối tham số ngoài danh sách (chỉ `posting-check` làm vậy); tham số khai báo được kiểm (vai trò lạ và `all` là 422, mã kỹ năng sai khuôn là 422, mã không có trong từ vựng là 404 `unknown_skill`).

## Clarifications

- 2026-12-08 (#118): người dùng chốt ngưỡng 30 tính trên số tin đã đọc được kỹ năng, đúng như code; lời AC của #117 và #186 đã sửa thành "postings read for skills". Code không đổi.
- `data.n` = `meta.cells[cell_id].n_by_measure.skill_count` = `n_scanned`; `data.n_entry` = `meta.cells[cell_id].n`. `n <= n_entry`. `Envelope` kiểm cả hai.
- Snapshot là snapshot của `skill-rates` (đọc được mới nhất có tỷ lệ kỹ năng và nguồn), không trộn hai snapshot (đợt 2026-12-08, thay quyết định cũ "snapshot có cặp mới nhất"). Snapshot đó có hàng cặp (vai trò nào cũng được): phục vụ. Không có hàng cặp nào: nếu có ô entry với `n_scanned >= min_sample` thì cặp chưa được tính cho snapshot này (công bố trước migration 0017): 404 `unknown_cell`; nếu không ô nào đủ mẫu thì phục vụ snapshot đó (mọi vai trò `not_enough_data`, hoặc `ok` rỗng theo `n`). Không có snapshot nào có tỷ lệ kỹ năng: 404 `unknown_cell`. `meta.snapshot_date` bằng ngày của `skill-rates`.
- Vai trò có hàng cặp mà `n_scanned` khác `n_scanned` của `stat_skill_rates` ở ô entry, hoặc lớn hơn `n` của ô: lỗi máy chủ (hàng hỏng). Mã kỹ năng đã lưu mà bộ từ vựng hiện hành không còn: cặp đó bị bỏ trước khi xếp hạng và cắt (ghi cảnh báo), không làm hỏng route.
- Dữ kiện đã quét bằng từ vựng khác phiên bản hiện hành làm `aggregate` dừng (như `skill_rates`); `vocab_version` được ghi ở mỗi hàng.
- Dữ liệu giả: `frontend` có `skill_count = 140` (đủ mẫu), nên ca dưới ngưỡng của bản giả là `game` (`n = 43`, `skill_count = 12`); `backend` có 21 cặp (java có 13) để giới hạn 10 có tác dụng cả khi lọc; `mobile` đúng 30; `data_analyst` đủ mẫu mà không có cặp (ok rỗng). Fixture của web (`web/tests/fixtures/skill-pairs-*.json`) là response của API giả, không viết tay: `backend`, `backend&skill=sql`, `game` (12/30), `data_analyst`; `tests/api/test_ad17_web_fixtures.py` so từng file với response.
- Khi lọc, web hiện kỹ năng có mã khác `data.skill.code` (không dựa vào vị trí `skills[1]`); liên kết "Hay đi cùng" có tên truy cập `Hay đi cùng <kỹ năng>` (chứa chữ nhìn thấy).
- Chữ hiển thị (web) không được dùng: "phần lớn", "đa số", "phổ biến", "hay gặp", "thường gặp", "nhiều tin", "mọi tin", "hầu hết", "thường chạy".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Từ 30 tin trở lên thì thấy các cặp hay đi cùng nhau (Priority: P1)

**Why this priority**: AC1 của #117, AC1 của #184 và #185.

**Independent Test**: `tests/api/test_gh117_skill_pairs.py`, `tests/api/test_gh117_skill_pairs_stat.py`, `tests/domain/test_gh117_skill_pairs_domain.py`, `tests/steps/test_gh117_skill_pairs_steps.py`, `web/tests/gh117-skill-pairs-view.test.ts`, `web/tests/gh117-skill-pairs-screen.test.tsx` (test `ad17 gh117 ac1`).

**Acceptance Scenarios**:

1. **Given** vai trò backend có 52 tin entry đã quét kỹ năng, **When** gọi `GET /api/v1/skill-pairs?role=backend`, **Then** `status = ok`, tối đa 10 cặp theo số tin giảm dần, mỗi cặp có hai kỹ năng (mã và tên), `count` và `share` (`kind = pair_share`, `value = count / n`).
2. **Given** hai cụm cùng chứa kỹ năng ở hai tin khác nhau của cùng một cụm, **When** `aggregate`, **Then** cụm đó đếm một lần vào cặp (quy tắc hợp) và mẫu số bằng `n_scanned` của `stat_skill_rates`.
3. **Given** số cụm có cả hai kỹ năng, **When** `aggregate`, **Then** `stat_skill_pairs` chỉ có cặp `n_both >= 1`, với `skill_a < skill_b`.
4. **Given** đủ mẫu, **When** mở `/ky-nang-di-cung?role=backend`, **Then** mỗi dòng ghi "<A> + <B>" và "<share> tin có cả hai (<count>/<n>)", dưới dòng "Trong các tin entry-level (Intern, Fresher, Junior) của <vai trò>" và ô số riêng "Tính trên <n> tin" (DEC-6, #132; đổi 2026-12-10).
5. **Given** hai snapshot đã công bố, snapshot mới nhất của `skill-rates` chưa có hàng cặp và không ô entry nào đủ mẫu, **When** gọi API, **Then** trả snapshot mới nhất đó (`not_enough_data`), không rơi về snapshot cũ có cặp; còn nếu snapshot đó có ô entry đủ mẫu mà không có hàng cặp thì 404 `unknown_cell`.

### User Story 2 - Dưới 30 tin thì nói chưa đủ dữ liệu và không có cặp (Priority: P1)

**Why this priority**: AC2 của #117, AC2 của #185.

**Independent Test**: `test_gh117_skill_pairs.py::test_ad17_gh117_ac2_*`, `test_gh117_skill_pairs_stat.py`, `test_gh117_skill_pairs_domain.py`, `web/tests/gh117-skill-pairs-*.test.ts(x)` (`ad17 gh117 ac2`, fixture `skill-pairs-game.not-enough.json`).

**Acceptance Scenarios**:

1. **Given** vai trò có 29 cụm đã quét, **When** `aggregate`, **Then** vai trò đó không có hàng nào ở `stat_skill_pairs`; đúng 30 thì có.
2. **Given** vai trò có 12 tin đã quét trong 43 tin entry (`game` của bản giả), **When** gọi API, **Then** `status = not_enough_data`, `n = 12`, `n_entry = 43`, `pairs = []`, `meta.cells[...].insufficient_by_measure.skill_count = true`.
3. **Given** dưới ngưỡng, **When** mở màn, **Then** ghi "Chưa đủ dữ liệu (12/30)" và không có cặp nào.
4. **Given** đủ mẫu nhưng chưa thấy cặp nào, **When** gọi API, **Then** `status = ok`, `pairs = []`; màn ghi "Chưa thấy cặp nào trong dữ liệu hiện có."

### User Story 3 - Từ một kỹ năng trên hồ sơ kỹ năng mở ra các cặp của nó (Priority: P1)

**Why this priority**: AC3 của #117 (phần web) và bộ lọc của API (#184).

**Independent Test**: `test_gh117_skill_pairs.py::test_ad17_gh117_ac3_*`, `test_gh117_skill_pairs_stat.py`, `web/tests/gh117-skill-pairs-*.test.ts(x)` (`ad17 gh117 ac3`, fixture `skill-pairs-backend.sql.json`).

**Acceptance Scenarios**:

1. **Given** hồ sơ kỹ năng của backend (#111), **When** bấm "Hay đi cùng" (tên truy cập "Hay đi cùng SQL") ở dòng kỹ năng SQL, **Then** mở `/ky-nang-di-cung?role=backend&skill=sql`: tiêu đề "Kỹ năng hay đi cùng SQL", chỉ các cặp có SQL, mỗi dòng ghi tên kỹ năng kia (kỹ năng có mã khác SQL).
2. **Given** `skill=sql`, **When** gọi API, **Then** mọi cặp có `skills[0].code = "sql"`, `data.skill = {code, name}`, và cặp sắp theo `count` giảm dần rồi mã kỹ năng kia tăng dần; tối đa 10 cặp.
3. **Given** mã kỹ năng không có trong bộ từ vựng, **Then** 404 `unknown_skill`; mã sai khuôn là 422.
4. **Given** đang xem màn đã lọc, **When** bấm "Xem mọi cặp của vai trò", **Then** về `/ky-nang-di-cung?role=backend` (bỏ `skill`); có liên kết quay về `/ho-so-ky-nang?role=backend`.
5. **Given** hồ sơ kỹ năng, **Then** có liên kết "Xem kỹ năng hay đi cùng nhau" cho vai trò, và dòng kỹ năng vẫn giữ ô tick và "Xem lộ trình học", các đích bấm cao tối thiểu 44px.

### User Story 4 - Ràng buộc kiến trúc (Priority: P2)

**Why this priority**: AC của #187, AD-5, AD-7, AD-17, AD-22.

**Independent Test**: `tests/tools/test_gh117_ad7.py`, `tests/db/test_gh117_skill_pairs_table.py` (`ad4`, `ad25`), `tests/api/test_ad17_*.py`, `web/tests/gh117-skill-pairs-*.test.ts(x)` (`ad22 gh117`).

**Acceptance Scenarios**:

1. **Given** API, **Then** chỉ `haido_api/stat_market.py` đọc `stat_skill_pairs`, không có `GROUP BY`/`COUNT`, không đọc `job_*` (AD-7).
2. **Given** mọi `Stat` của response, **Then** `display` khớp `suppression_for` trên `skill_count` (AD-17).
3. **Given** migration 0017, **Then** là head duy nhất, bảng có đủ cột và CHECK (`skill_a < skill_b`, `n_both >= 1`, `n_both <= n_scanned`), hạ cấp bỏ bảng và nâng lại được.
4. **Given** web, **Then** không có phép tính nào trên số của API (AD-22): tỷ trọng đọc từ `Stat`.

## Requirements *(mandatory)*

- **FR-001**: `aggregate_skill_pairs` là hàm thuần ở `haido_core/domain/skill_pairs.py`, dùng đúng dân số, quy tắc hợp và mẫu số của `aggregate_skill_rates`.
- **FR-002**: `stat_skill_pairs` được ghi bởi bước `aggregate` trong cùng transaction với các bảng `stat_*` khác, qua `snapshot_store.replace_stats` (xóa rồi ghi theo snapshot, kiểm `n_scanned <= n` của ô entry).
- **FR-003**: Một hàm dựng `data` (`haido_api/skill_pairs.py::build_skill_pairs`) dùng cho cả `StatMarket` và `FakeMarket`.
- **FR-004**: Mã yêu cầu: không có FR nào cho cặp kỹ năng (US-A8); mọi test của #117 (Python và web) mang một mã AD thật nó bảo vệ cộng số issue (#187 AC2): `ad5_gh117` (đếm, miền), `ad17_gh117` (hình response, ngưỡng, thứ tự, chọn snapshot, fixture web), `ad7_gh117` (chỉ đọc `stat_*`, không gộp), `ad4_gh117` (bảng, CHECK, ghi cùng transaction), `ad25_gh117` (migration, head), `ad22 gh117` (web không tính lại số). Test web ghi mã ở đầu tên (`ad17 gh117 ac1: ...`, `ad22 gh117: ...`).

## Success Criteria

- **SC-001**: Mỗi AC của #117 (AC1 đến AC3) có ít nhất một scenario ở trên và một test.
- **SC-002**: Toàn bộ test Python và vitest xanh; `tools/gates/check_gates.py` pass; `uv run ruff check .` sạch; alembic có một head `0017_haido_skill_pairs`.

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json`, `haido_api/schemas/market.py` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#139 AC2)

Sửa file chung với issue này (`tools/gates/check_gates.py`, `tools/gates/deferred.json`, test của cổng): cổng FR-22 thêm probe tín hiệu và câu nhận định, mục `FR-22` rời sổ hoãn (sổ nay `{}`). Hành vi và AC của issue này không đổi.

**Đợt 2026-12-08 (#125):** #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `posting-check`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `docs/api/openapi.json`, `docs/api/envelope-meta.md`, `tests/api/test_ad17_ordinal_allowlist.py` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_core/db/tables.py` (thêm bảng `stat_posting_distributions`); `haido_core/db/snapshot_store.py` (`replace_stats` nhận thêm `posting_distributions` (xóa, kiểm tổng, ghi cùng transaction)); `haido_core/steps/aggregate.py` (bước `aggregate` ghi thêm phân bố số năm và số kỹ năng của ô); `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)); `tests/db/test_ad4_snapshot_schema.py` (thêm bảng vào danh sách); `tests/db/test_gh117_skill_pairs_table.py` (head Alembic không còn là 0017); `tests/db/test_dat20_stat_tables.py` (head Alembic 0017 → 0018); `tests/db/test_dat29_stat_skill_rates.py` (head Alembic 0017 → 0018); `tests/db/test_fr33_stat_city_shares_level.py` (head Alembic 0017 → 0018); `tests/db/test_fr33_stat_years.py` (head Alembic 0017 → 0018); `tests/db/test_gh115_language_columns.py` (head Alembic 0017 → 0018); `tests/db/test_gh164_work_model_columns.py` (head Alembic 0017 → 0018); `tests/db/test_gh283_facts_labels.py` (head Alembic 0017 → 0018); `tests/db/test_gh285_fact_city.py` (head Alembic 0017 → 0018). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
