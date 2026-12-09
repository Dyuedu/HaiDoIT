# Feature Specification: Hình response của lộ trình học và dữ liệu giả

**Feature Branch**: `gh-212-hinh-lo-trinh-hoc`

**Created**: 2026-11-12

**Status**: Đợt 2026-12-07 (#121, DEC-14 sửa): tài liệu thành `resources` (2 đến 5, có `kind` và `cost`, cho phép trả phí có nhãn) và thêm `not_on_path`; xem phần "Đợt 2026-12-07 (#121, DEC-14 sửa)" ở cuối file. Hình response đổi: `resource{title,url}` thành `resources[]`, thêm `not_on_path`; FR-003 và FR-007 đọc theo đó. (Cũ:) Implemented, chờ merge. 2026-12-05 (#371, DEC-14 (người dùng quyết định 2026-12-05, #371)): "chưa có lộ trình đã rà soát" (scenario 7, 8a, FR-008) nay là "chưa có lộ trình trong file nội dung"; hình response không đổi. Đợt 2 (2026-11-12) sửa theo review; đợt 3 (2026-11-15) gộp main và đưa `spark`, `airflow`, `pandas` trở lại; đợt 4 (2026-11-16) fixture `skill_rates` mở rộng theo #149; đợt 5 (2026-11-16) `prepared_text.py` chuẩn hóa NFKC và bắt "phần trăm" mọi kiểu viết theo review #138; đợt #217 (2026-11-25) `fetchLearningPath` kiểm envelope chặt hơn, hình response không đổi; đợt B của #217 (2026-11-25) chặng thành chủ đề (`title`, `choose_one`): xem `tdd.md`. Đợt 2026-12-07 (#115, review fixes): #115 sửa 10 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); đổi 1 file test riêng của issue này; hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117): #117 sửa 11 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117, fixture web): #117 thêm bốn ca `skill-pairs` vào `tests/api/test_ad17_web_fixtures.py` (chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#118): #118 sửa 11 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `haido_core/domain/envelope.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#212](https://github.com/Dyuedu/HaiDoIT/issues/212) — Agree the learning-path response shape and add fake data. Phục vụ story #121 (US-C1: biết nên học gì trước cho vai trò đã chọn) và cũng phải đủ cho story #122 (so sánh hai hướng: "N of M skills on this path", số tin entry-level của từng vai trò; task #220, #221).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Một hình response cho màn lộ trình và bước dựng lộ trình (Priority: P1)

Người làm màn lộ trình (#217), người làm bước dựng lộ trình thật (#213, #216) và người viết lời dẫn (#218) dựng trên cùng một hình: `GET /api/v1/learning-path?role=&level=&have=` trả các kỹ năng đã xếp sẵn theo chặng, mỗi kỹ năng có tỷ lệ xuất hiện.

**Why this priority**: AC thứ nhất của #212 ("The response lists skills in stages, each with a share").

**Independent Test**: `tests/api/test_fr22_learning_path.py`.

**Acceptance Scenarios**:

1. **Given** API chạy nguồn giả, **When** gọi `learning-path?role=backend&level=entry`, **Then** body là `Envelope[LearningPathData]`, `data.status = ready`, `data.stages` đánh số 1..k, mỗi chặng là một chủ đề có `title` và `choose_one`, mỗi kỹ năng có `skill`, `rate`, `group`, `foundation_for`, `prerequisite_for`, `have`, `blurb`, `resources` (đợt 2026-12-07: thay `resource`) và `data.not_on_path`.
2. **Given** một chặng, **When** đọc thứ tự kỹ năng, **Then** theo (nhóm cốt lõi trước thường gặp, tỷ lệ giảm dần, mã A–Z) (FR-22); không kỹ năng nào đứng ở chặng sớm hơn hoặc bằng chặng của kỹ năng nó cần.
3. **Given** `rate` của mọi kỹ năng, **When** so với `skill-rates` cùng vai trò, cấp, ô, **Then** cùng giá trị, cùng `display`, cùng `group` (story #121: khớp hồ sơ kỹ năng #111).
4. **Given** `have=java,sql`, **When** gọi, **Then** hai kỹ năng đó có `have = true`, `have_on_path = 2`, `path_size = M`, `current_stage` là chặng đầu chưa xong (chặng `choose_one` xong khi có một kỹ năng, chặng khác khi có mọi kỹ năng); thứ tự và số chặng không đổi.
5. **Given** `have` chứa mã đúng định dạng nhưng không có trên lộ trình, **When** gọi, **Then** mã đó nằm ở `have_ignored` (xếp A–Z), không tính vào `have_on_path`; mã trùng chỉ tính một lần.
6. **Given** `have` có mã sai định dạng, hoặc hơn 200 mã, hoặc phần tử rỗng, **When** gọi, **Then** 422 `invalid_query`. `have` rỗng coi như không gửi.
7. **Given** vai trò chưa có lộ trình đã rà soát, **When** gọi, **Then** 200, `status = not_ready`, không có chặng, `current_stage = null`, `have_on_path = path_size = 0`, envelope và `meta` vẫn đủ (`entry_cell_id` có trong `meta.cells`).
8. **Given** ô entry của vai trò dưới 30 tin và ô vai trò × mọi cấp đủ 30 (backend ở cấp `intern`), **When** gọi, **Then** `data.cell_id` là `vn.backend` (quay về trong cùng vai trò, FR-19), mọi `rate` có số, `meta.cells[cell_id].fallback_label` ghi tỷ lệ tin Mid trở lên tính từ chính `seniority_mix` của ô, `entry_cell_id` vẫn trỏ ô entry và `meta.cells[entry_cell_id].n` là số tin entry-level (#221).
8a. **Given** không ô nào trong vai trò đạt 30 tin (data_engineer: ô entry n = 4, `vn.data_engineer` n = 22), **When** gọi, **Then** lộ trình vẫn `ready` (đã rà soát) nhưng mọi `rate` là `null_data`, `group = null`, `foundation_for` rỗng; `cell_id` là ô cuối đã thử trong vai trò (`vn.data_engineer`); `fallback_label` nói cả hai ô chưa đạt 30 tin nên chưa hiển thị tỷ lệ. `cell_id` không bao giờ là ô của vai trò khác (FR-19).
8b. **Given** bản giả không có ô tỷ lệ phủ hết kỹ năng của lộ trình (data_engineer ở `senior`), **When** gọi, **Then** 404 `unknown_cell`, không bao giờ 500: bản giả chỉ ném `UnknownCell` với yêu cầu hợp lệ.
9. **Given** dữ liệu sai hợp đồng (rate khác ô, chặng không liền nhau, sai thứ tự, mã lặp, tham chiếu không có trên lộ trình, kỹ năng đứng trước kỹ năng nó cần, đếm sai, `not_ready` mà có chặng), **When** dựng `LearningPathData`, **Then** lỗi.
10. **Given** cùng yêu cầu gọi hai lần, **Then** body giống hệt (có test `determinism`).

---

### User Story 2 - Dữ liệu giả có sẵn cho màn hình (Priority: P1)

**Why this priority**: AC thứ hai của #212 ("Fake data is available to the screen").

**Independent Test**: `tests/api/test_fr22_learning_path.py`, `tests/api/test_ad17_web_fixtures.py`, `web/tests/fr22-learning-path-fixture.test.ts`.

**Acceptance Scenarios**:

1. **Given** dữ liệu giả, **When** liệt kê vai trò, **Then** `backend` entry sẵn sàng (n >= 30, 8 chặng trong đó hai chặng chọn một, 12–16 kỹ năng, có kỹ năng nền tảng, cốt lõi và thường gặp xen trong một chặng), `backend` intern sẵn sàng qua `vn.backend` (có số, nhãn ghi tỷ lệ Mid trở lên), `data_engineer` entry sẵn sàng nhưng mọi tỷ lệ `null_data`, mọi vai trò khác của `config/rules.toml` là `not_ready`. `ai_ml` entry là `not_ready` nhưng có `skill-rates` để mở hồ sơ kỹ năng (#111); `qa` là `not_ready` không có hồ sơ kỹ năng. *(2026-11-16, #149: mọi vai trò có `skill-rates` ở `entry` và `all`, nên `qa` · `entry` có hồ sơ kỹ năng; `qa` · `senior` vẫn không. `backend` · `all` có ô `vn.backend` nên lộ trình sẵn sàng, không còn 404.)*
2. **Given** mọi mã kỹ năng trong `skill-rates` và `learning-path` giả, **When** so với `haido_core/vocab/skills_seed.json`, **Then** đều thuộc danh sách mồi, và đều là snake_case.
3. **Given** lời dẫn và tên tài liệu (`resources[].title`) của mọi kỹ năng trong fixture, **When** quét bằng `haido_core/vocab/prepared_text.py`, **Then** không có chữ số ngoài tên công nghệ (khớp nguyên từ), không có `%`; lời dẫn không nói bao nhiêu tin đòi kỹ năng. Số viết bằng chữ ngoài phạm vi. Hàm kiểm trên văn bản đã chuẩn hóa NFKC (`％`, `²`, `①`, chữ số toàn chiều; "phần trăm" viết hoa, NFD, nhiều dấu cách, dấu cách không ngắt hay xuống dòng đều bị bắt). Cổng CI FR-24 của #138 dùng lại hàm này (đợt 5, 2026-11-16).
4. **Given** `web/tests/fixtures/learning-path-*.json` (backend, backend có `have`, backend intern, data_engineer, data_engineer có `have` theo ví dụ FR-24, ai_ml, qa), **When** so với response của API giả, **Then** giống hệt.
5. **Given** mọi vai trò của `config/rules.toml` × mọi `LevelCode`, có và không có `have`, **When** quét, **Then** mọi response là 200 hoặc 404, không bao giờ 500, và mọi 200 giữ các điều kiện: mọi kỹ năng `core`/`common` của ô tỷ lệ có trên lộ trình, kỹ năng nhóm khác `core`/`common` có `foundation_for` không rỗng, `cell_id` thuộc vai trò đã chọn.
6. **Given** đồ thị `requires` có mã không có nút hoặc chu trình, **When** tính chặng, **Then** `PathGraphError` rõ ràng (không `KeyError`, không `RecursionError`); fixture thật không có lỗi đó.
7. **Given** hồ sơ {java, sql, git} và vai trò Data Engineer (FR-24), **When** gọi, **Then** `sql` và `git` có `have = true`, `have_on_path = 2` trên `path_size = 13`, `java` nằm ở `have_ignored`.

---

### Edge Cases

- Cấp bậc khác `entry` của vai trò sẵn sàng (backend, data_engineer): bản giả chỉ có ô `entry`, như `skill-rates` giả, nên 404 `unknown_cell`. Lộ trình dùng đúng ô mà `skill-rates` của cùng (vai trò, cấp) dùng.
  **Cập nhật 2026-11-27 (#230)**: câu trên không còn đúng cho `backend`. Bản giả nay có ô `vn.backend.junior` (n = 32) nên `backend` ở cấp `junior` trả 200 (ô riêng, không quay về), và `intern` trả 200 qua ô `vn.backend` (như trước); chỉ các cấp còn lại của `backend` (`fresher`, `mid`, `senior`...) và các cấp khác `entry` của `data_engineer` vẫn 404. AC của #212 không đổi: lộ trình vẫn dùng đúng ô mà `skill-rates` cùng (vai trò, cấp) dùng.
- Vai trò `not_ready` ở mọi cấp hợp lệ: 200 `not_ready`; `entry_cell_id` là ô entry của vai trò bất kể cấp.
- Vai trò không có trong `config/rules.toml` (kể cả `all`): 404 `unknown_cell`, như `city-shares`.
- Kỹ năng nền tảng (FR-20): có thể thuộc nhóm `company_specific`; chỉ kỹ năng nền tảng mới được như vậy.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `GET /api/v1/learning-path?role=<mã>&level=<cấp>&have=<mã,mã,...>`; `level` dùng `LevelCode` như `city-shares`, mặc định `entry` (DEC-8, #134); `have` tùy chọn, tối đa 200 mã (AD-22), mỗi mã theo `SKILL_CODE_PATTERN`.
- **FR-002**: `data` có `role`, `level`, `status` (`ready` hoặc `not_ready`), `cell_id` (null khi `not_ready`), `entry_cell_id`, `stages`, `current_stage`, `have_on_path`, `path_size`, `have_ignored`.
- **FR-003**: Mỗi chặng `{stage, title, choose_one, skills}`; `choose_one` cần ít nhất hai kỹ năng; mỗi kỹ năng `{skill, rate, group, foundation_for, prerequisite_for, have, blurb, resources[{title,url,kind,cost}]}`; `data.not_on_path` (đợt 2026-12-07). `rate` là `Stat` `skill_rate` có `cell_id = data.cell_id`.
- **FR-004**: Máy chủ trả lộ trình đã xếp (AD-7) và tự đếm `have_on_path`, `path_size`, `current_stage`, `have_ignored` (AD-22). Web không sắp xếp, không đếm.
- **FR-005**: **Hợp đồng cho #213: chặng là thuộc tính của nút kỹ năng**, không phụ thuộc `have`. Lọc theo `have` không bao giờ đổi chặng hay thứ tự của kỹ năng; chỉ đổi `have`, `current_stage`, `have_on_path`, `have_ignored`. Chặng là chủ đề khai báo trong file lộ trình (`topics`); kỹ năng cần học trước luôn ở chủ đề trước, sai thì `PathGraphError`. Chủ đề không còn kỹ năng thì bỏ, chủ đề chọn một chỉ còn một kỹ năng thì thành thường.
- **FR-006**: Khóa xếp trong chặng theo FR-22: (nhóm: cốt lõi, thường gặp, riêng công ty, ẩn; tỷ lệ giảm dần; mã A–Z). Không kỹ năng nào ở chặng sớm hơn hoặc bằng chặng của kỹ năng nó cần.
- **FR-007**: Lời dẫn là câu chữ viết sẵn, không có chữ số ngoài tên công nghệ, không `%` (FR-23, DEC-6 #132), không nói về tần suất trong tin tuyển dụng; tài nguyên là 2 đến 5 link có phân loại (đợt 2026-12-07; có thể trả phí khi có nhãn, luôn có một `learn` miễn phí), trung lập về nhà cung cấp khi kỹ năng trung lập.
- **FR-008**: Phép có biến chọn nguồn `HAIDO_MARKET_SOURCE_LEARNING_PATH`, mặc định `fake`. `StatMarket.learning_path` trả `UnknownCell` cho tới #216; từ 2026-11-25 (#216) trả `not_ready` khi vai trò chưa có lộ trình đã rà soát.
- **FR-009**: Số tin entry-level của vai trò là `meta.cells[entry_cell_id].n`, có cả khi `cell_id` đã quay về ô khác (#221).

- **FR-010 (đối chiếu FR-20/FR-22)**: Response **giữ kỹ năng đã có** (`have = true`) trên lộ trình và tính chúng vào `path_size`, khác chữ "kỹ năng đã có không nằm trong lộ trình" của FR-20/FR-22. Lý do: #121 AC3 và #220/FR-24 cần "N of M skills on this path" và tô kỹ năng trùng hồ sơ; chặng là thuộc tính của nút nên `have` không đổi thứ tự (FR-005). Web tô kỹ năng đã có chứ không ẩn.
- **FR-011**: FR-19 trong vai trò: quay về chỉ đi vai trò × cấp rồi vai trò × mọi cấp; `cell_id` không bao giờ là ô của vai trò khác. Không ô nào đạt 30 thì mọi `rate` là `null_data`, `group = null`, lộ trình vẫn `ready`, `cell_id` là ô cuối đã thử. Ở bước vai trò × mọi cấp, nhãn ghi tỷ lệ tin Mid trở lên.
- **FR-012**: `foundation_for` = các kỹ năng `core` hoặc `common` trên lộ trình có kỹ năng này là tổ tiên, bắc cầu qua `prerequisite_for` (cháu cũng tính); `prerequisite_for` chỉ cạnh trực tiếp. Rỗng khi nhóm bị ẩn. Kỹ năng riêng công ty trên lộ trình phải có `foundation_for` không rỗng.
- **FR-013**: Hợp đồng AD-17 có một ngoại lệ có tên: dấu `Ordinal` cho vị trí và số đếm trên chính các mã kỹ năng của người dùng (AD-22): `PathStage.stage`, `LearningPathData.current_stage`, `have_on_path`, `path_size`; không bao giờ là số tin, tỷ lệ, tỷ trọng hay n. Chỉ miễn khi kiểu đúng là `Ordinal` hoặc `Ordinal | None` và giá trị là `int` không âm (không `bool`); kiểu ghép vẫn bị kiểm; tập trường bị khóa bằng test.
- **FR-014**: `have`: trần 200 đếm trên số mã gửi lên trước khi loại trùng; chỉ đọc một tham số `have` (lặp thì lấy cái cuối); 200 mã dài có thể làm URL khoảng 8 KB. Web chỉ lọc đầu vào (bỏ trùng, bỏ mã sai định dạng, rồi cắt 200), không đếm hay sắp xếp.

### Key Entities

- **Kỹ năng trên lộ trình**, **Chặng**, **Lộ trình** (xem `data-model.md`).

## Success Criteria *(mandatory)*

- **SC-001**: `uv run pytest -q` xanh, không skip vì thiếu DB.
- **SC-002**: `cd web && npm run test` xanh, có `tests/fr22-learning-path-fixture.test.ts`.
- **SC-003**: `docs/api/openapi.json` và `docs/api/envelope-meta.md` mô tả route mới.

## Assumptions

- Mã kỹ năng trong dữ liệu giả chỉ lấy từ `skills_seed.json`. Từ #283 bản mồi có 225 mã, gồm `spark`, `airflow`, `pandas`; bản giả dùng lại ba mã này (đợt 3), không còn thay tạm.
- Đợt 1 để data_engineer quay về `vn.all.entry` (mọi vai trò); đợt 2 bỏ vì FR-19 giữ quay về trong vai trò. Demo quay về có số là backend ở `intern` (`vn.backend`, n = 157); demo "chưa đủ dữ liệu" là data_engineer ở `entry`. Tỷ lệ của `vn.backend` trong `fake_market.json` là số giả do đợt 2 đặt (157 tin, nhóm theo θ), không phải số đo thật.
- Hàm kiểm lời dẫn ở `haido_core/vocab/prepared_text.py` là nơi cổng CI FR-24 của #138 lấy quy tắc FR-23 (`tools/gates/check_gates.py` đổi ở #138, không phải ở #212). Số viết bằng chữ ngoài phạm vi. Tên công nghệ như "Java 17" được che nguyên từ; "Java 17 năm" vẫn qua vì "Java 17" là đúng một tên công nghệ.
- `cell_id = null` khi `not_ready` (không có ô nào cho tỷ lệ).

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do sửa: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121.

Hình response đổi: `resource{title,url}` thành `resources[]`, thêm `not_on_path`; FR-003 và FR-007 đọc theo đó.

Scenario của đợt này (mỗi AC của thay đổi có một scenario; test nằm ở `tests/api/test_gh121_tai_lieu_lo_trinh.py` và `web/tests/gh121-tai-lieu-lo-trinh.test.tsx`):

1. **Given** file nội dung có kỹ năng với `resources` gồm 2 đến 5 tài liệu `{title, url, kind, cost}` đúng luật, **When** `load_paths`, **Then** nạp được và giữ nguyên thứ tự; **Given** khóa cũ `resource`, hoặc `resources` ngoài 2 đến 5 mục, tiêu đề rỗng, URL không `https://` có tên miền, `kind` hay `cost` ngoài tập, khóa thừa hay thiếu, URL trùng trong cùng kỹ năng, **Then** `ValueError` nêu vai trò và mã kỹ năng, không nạp nửa vời.
2. **Given** một kỹ năng, **When** nạp, **Then** có ít nhất một tài liệu `learn` miễn phí, tối đa một `overview`, xếp theo loại (`overview`, `learn`, `practice`) và trong cùng loại miễn phí trước trả phí; ngược lại là `ValueError`.
3. **Given** `resource_domains` (list không rỗng các tên miền viết thường, không trùng) ở cấp trên của file, **When** nạp, **Then** tên miền của URL phải bằng một mục hoặc là tên miền phụ của nó (`docs.python.org` khớp `python.org`, `evilpython.org` thì không); thiếu hay sai `resource_domains`, hay khóa lạ ở cấp trên (ngoài `_note`, `resource_domains`, `roles`), là `ValueError`.
4. **Given** `GET /api/v1/learning-path` ở vai trò có lộ trình, **When** đọc `data.stages[].skills[]`, **Then** mỗi kỹ năng có `resources` (2 đến 5, đúng luật trên, schema kiểm lại) thay cho `resource`; `PathResource` có `kind` và `cost`.
5. **Given** ô đã dùng (sau khi quay về) có kỹ năng `core` hoặc `common` mà vai trò không có nút, **When** gọi, **Then** `data.not_on_path` là mã các kỹ năng đó, core trước common, tỷ lệ giảm dần, mã A-Z; rỗng khi nhóm bị ẩn hay `not_ready`; không trùng và không có trên lộ trình (schema kiểm).
6. **Given** màn lộ trình, **When** mở ngăn một kỹ năng, **Then** tài liệu gom dưới "Tìm hiểu" (overview), "Học" (learn), "Thực hành" (practice), bỏ nhóm rỗng, giữ thứ tự API; mỗi link có nhãn chữ "Miễn phí" hoặc "Trả phí" và mở tab mới với `rel="noopener noreferrer"`.
7. **Given** `not_on_path` không rỗng, **When** mở màn lộ trình, **Then** có một câu "Các kỹ năng phổ biến ở cấp này chưa có trong lộ trình: A, B." (tên theo từ vựng, không chữ số, không đếm); rỗng thì không có câu.
8. **Given** envelope có `resources` sai hợp đồng hay thiếu `not_on_path`, **When** web đọc, **Then** coi là không đọc được (như mọi lỗi hợp đồng khác).

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json`, `haido_api/schemas/market.py` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `haido_api/advisor_service.py`: lần chờ mô hình bị chặn trong hạn tổng 15 giây (`model_wait_seconds`) và ghi log `advisor_roadmap_elapsed_ms` không kèm chữ CV.

Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#108, #197)

Đợt này sửa file mà issue này từng đụng: `haido_core/extract/advisor.py`: câu trả lời của mô hình có chữ số ngoài tên công nghệ, `%`, từ cấm của #108 AC3 hoặc mảnh system prompt bị bỏ cả câu (auto rơi về bộ dựng thị trường, llm ném `AdvisorGenerationError`) thay vì được viết lại; `RawAdvisorPlan` thêm `vocab_version`, `input_tokens`, `output_tokens`; `haido_api/schemas/learning_path.py`: `ExtractTrace` thêm `vocab_version` (mặc định `seed_version()`), `input_tokens`, `output_tokens` (mặc định `null`). Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#139 AC2)

Sửa file chung với issue này (`tools/gates/check_gates.py`, `tools/gates/deferred.json`, test của cổng): cổng FR-22 thêm probe tín hiệu và câu nhận định, mục `FR-22` rời sổ hoãn (sổ nay `{}`). Hành vi và AC của issue này không đổi.

**Đợt 2026-12-08 (#125):** #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `posting-check`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `config/rules.toml`, `docs/api/openapi.json`, `docs/api/envelope-meta.md`, `tests/api/test_ad17_ordinal_allowlist.py` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
