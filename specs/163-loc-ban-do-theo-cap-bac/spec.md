# Feature Specification: Lọc bản đồ theo cấp bậc

**Feature Branch**: `gh-163-loc-ban-do-theo-cap-bac`

**Created**: 2026-11-11

**Status**: Implemented. Cập nhật 2026-11-13 theo #293: bộ chọn cấp bậc là `<select>` thay cho hàng nút `aria-pressed` (hành vi và AC không đổi). Cập nhật 2026-11-12 theo #280: web gửi thêm `years` (mặc định `any`), hai bảng stat có thêm `years` trong khóa; số của mọi cấp ở `years = any` không đổi. Không AC nào của #163 đổi. 2026-11-19 (#324): câu chữ trên màn viết lại bằng tiếng Việt dễ hiểu (bỏ nhãn `n = `, "snapshot"); số và hành vi không đổi. Cập nhật 2026-12-01 (#164): thêm kiểu làm việc (cột `work_model`, bốn số của `stat_cells` (NULL là chưa đo), migration 0011; `classify_version` và `config_version` của `rules.toml` cùng tăng như #283 FR-005); hành vi và AC của issue này không đổi. Đợt 2026-12-07 (#115, review fixes): #115 sửa 15 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); đổi 1 file test riêng của issue này; hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117): #117 sửa 14 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117, web): #117 sửa 1 file web mà issue này từng đụng (chỉ thêm; chi tiết ở plan.md và tdd.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117, fixture web): #117 thêm bốn ca `skill-pairs` vào `tests/api/test_ad17_web_fixtures.py` (chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#118): #118 sửa 10 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `haido_core/config.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/steps/aggregate.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Đợt 2026-12-10 (#400): hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#163](https://github.com/Dyuedu/HaiDoIT/issues/163) — The map has a level filter. It opens on the default level recorded on #134, and changing the level updates the table and the chart together. Phục vụ story [#112](https://github.com/Dyuedu/HaiDoIT/issues/112). Quyết định ràng buộc: [#134](https://github.com/Dyuedu/HaiDoIT/issues/134) (cấp mặc định và cách chia cấp), [#260](https://github.com/Dyuedu/HaiDoIT/issues/260) (không đổi ngưỡng, θ, lưu ý độ phủ).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Bản đồ mở ở cấp mặc định của #134 (Priority: P1)

Người mới vào nghề mở bản đồ và thấy bộ chọn cấp bậc đang ở "Mới vào nghề" (nhóm Intern + Fresher + Junior). Các lựa chọn đúng danh sách #134: nhóm mới vào nghề, từng cấp (Intern, Fresher, Junior, Mid, Senior, Lead), "Chưa ghi cấp bậc" và "Mọi cấp bậc". Số trên bản đồ là số của nhóm đó, nên khớp với mọi màn khác nói "mới vào nghề".

**Why this priority**: AC thứ nhất của #163. Câu hỏi của story #112 là "ở cấp của tôi", nên mặc định phải là cấp của người dùng chứ không phải mọi cấp.

**Independent Test**: Mở `MapScreen` với API giả. Lượt gọi đầu có `level=entry`, ô "Cấp bậc" đang chọn "Mới vào nghề" (từ #293; trước đó nút có `aria-pressed="true"`), danh sách option khớp `level_options` trong `config/rules.toml` cộng `all`.

**Acceptance Scenarios**:

1. **Given** trang vừa mở, **When** lượt gọi đầu đi ra, **Then** URL là `/api/v1/city-shares?role=all&level=entry&years=any` (từ #280 web gửi kèm mốc số năm) và ô "Cấp bậc" đang chọn "Mới vào nghề" (#293).
2. **Given** bộ chọn cấp bậc, **When** đọc danh sách option, **Then** thứ tự là entry, intern, fresher, junior, mid, senior, lead, unknown, all, nhãn tiếng Việt, trong một `<select>` có `<label>` hiện, cao tối thiểu 44px (#293; trước đó mỗi nút là `<button aria-pressed>`).
3. **Given** `config/rules.toml` có nhóm `entry = [intern, fresher, junior]`, **When** `aggregate` chạy, **Then** ô `entry` có n bằng tổng n của ba cấp và `unknown` không nằm trong nhóm.
4. **Given** API gọi không có `level`, **When** route xử lý, **Then** trả số của mọi cấp như trước (tương thích ngược); web luôn gửi `level` rõ ràng.

---

### User Story 2 - Đổi cấp bậc thì bảng và biểu đồ đổi cùng lúc (Priority: P1)

Người dùng bấm một cấp khác. Màn hiện "Đang tải số liệu…" thay cho số cũ, rồi biểu đồ 2D và bảng cùng hiện số của cấp mới, từ cùng một envelope. Response về muộn của cấp cũ bị bỏ.

**Why this priority**: AC thứ hai của #163. Bảng và biểu đồ lệch nhau là lỗi mà story #112 cấm ("cùng bộ số").

**Independent Test**: Test web đổi cấp rồi so số ở lối 2D và lối Bảng; test Python so `stat_cells` và `stat_city_shares` của từng cấp với số đếm tay.

**Acceptance Scenarios**:

1. **Given** bản đồ ở cấp `entry`, **When** bấm "Senior", **Then** gửi `level=senior`, hiện trạng thái đang tải, rồi cả thanh và bảng hiện số của `senior`.
2. **Given** người dùng bấm "Senior" rồi "Lead" nhanh, **When** response của "Senior" về sau cùng, **Then** màn vẫn hiện số của "Lead".
3. **Given** vai trò đã chọn và cấp đã đổi, **When** đổi vai trò, **Then** cấp được giữ nguyên và lượt gọi mang cả `role` lẫn `level`.
4. **Given** một vai trò không có tin nào ở cấp đã chọn, **When** API trả `unknown_cell`, **Then** màn hiện thông báo kèm ngày snapshot, bộ chọn cấp vẫn bấm được.
5. **Given** `aggregate` chạy cho snapshot S, **When** đọc `stat_city_shares` theo (role, level), **Then** mỗi (role, level) có đủ năm dòng thành phố và tổng tỷ trọng bằng 1; khi n của cấp đó bằng 0 thì toàn bộ rơi vào `unknown`.
6. **Given** `level` ngoài danh sách cấu hình, **When** gọi API, **Then** 422 `invalid_query` không lặp lại giá trị đã gửi.

---

### User Story 3 - Thành phố dưới 30 tin ở cấp đã chọn bị làm mờ như bản đồ mọi cấp (Priority: P1)

Ở cấp đã chọn, thành phố có dưới 30 tin vẫn có số nhưng mờ, có nhãn cỡ mẫu nhỏ, ô bảng ghi "chưa đủ dữ liệu". Quy tắc đúng như bản đồ mọi cấp; ngưỡng đọc từ `config/rules.toml`, không đổi.

**Why this priority**: AC thứ ba của #163 và là quy tắc ẩn số của AD-17.

**Independent Test**: Cấp có Đà Nẵng n < 30 cho `display = low_sample_shown`; test web kiểm thanh mờ (`data-low-sample`), nhãn "Mới có … tin, chưa đủ 30" (câu chữ theo #324) và ô bảng.

**Acceptance Scenarios**:

1. **Given** thành phố có n = 29 ở cấp `entry`, **When** API trả `city-shares`, **Then** `display = low_sample_shown` và `meta.cells[cell_id].n = 29`; n = 30 thì `shown`.
2. **Given** `display = low_sample_shown`, **When** web vẽ, **Then** thanh mờ có sọc, nhãn cỡ mẫu nhỏ luôn hiện, phần trăm chỉ hiện khi trỏ hoặc focus, ô bảng ghi "chưa đủ dữ liệu" và n.
3. **Given** mẫu nhỏ được quyết bằng n của ô (thành phố, vai trò, cấp), **When** cấp đổi, **Then** trạng thái mờ đổi theo n của cấp mới, không theo n của mọi cấp.

---

### Edge Cases

- Cấp `unknown` ("Chưa ghi cấp bậc") không thuộc nhóm `entry` (#134).
- Vai trò × cấp không có tin: API trả 404 `unknown_cell` kèm ngày snapshot (cùng hành vi vai trò không có tin).
- Snapshot cũ đã chốt trước khi có tính năng chỉ có cấp `all` và không sửa được: API chọn snapshot theo cấp, nên cấp khác `all` lùi về snapshot mới nhất có hàng của cấp đó (không đoán số từ ô khác); `all` vẫn đọc snapshot mới nhất. Nếu không snapshot nào có hàng của cấp đã chọn thì 404 `unknown_cell` không có ngày, thông báo nói chưa có snapshot công bố nào được tính cho cấp bậc này (không đổ lỗi cho vai trò). Cấu hình `level_groups` sai (không phải bảng, tên nhóm hay mã ngoài `a-z0-9_`) và nhóm có thành viên trùng bị từ chối; hạ cấp migration 0005 bỏ cả ô `stat_cells` theo cấp.
- Nguồn giả chỉ phục vụ `entry` và `all`; cấp khác trả `unknown_cell`.
- Ô của một cấp luôn có `seniority_mix` chỉ gồm các cấp thuộc nó và cộng lại bằng `n`.
- Số tin của tin cụm (#100) và nguồn bị loại (#263) giữ nguyên: mỗi cụm đếm một lần ở đúng một cấp.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `config/rules.toml` có `level_options` (thứ tự hiển thị, không gồm `all`) và bảng `level_groups` (`entry = [intern, fresher, junior]`). `haido_core/config.py` kiểm và báo lỗi tiếng Việt khi sai; `config_version` tăng. `min_sample`, `theta_*`, `coverage_notes` không đổi (#260).
- **FR-002**: `aggregate` ghi, cho mỗi vai trò (cùng `all`) và mỗi cấp trong `all` + `level_options`, năm dòng tỷ trọng thành phố và sáu ô (năm thành phố cộng `vn`). Ô nhóm có n bằng tổng n các cấp của nhóm. Cùng một transaction, cửa sổ 60 ngày, cụm, nguồn bị loại và `stat_sources` giữ nguyên.
- **FR-003**: `stat_city_shares` có thêm cột `seniority` trong khóa chính; hàng cũ nhận `all`. Migration mới nối vào head hiện tại. (#280, migration 0006: hai bảng stat có thêm `years` trong khóa; hàng của #163 là `years = any`.)
- **FR-004**: `GET /api/v1/city-shares` nhận `level` tùy chọn, giá trị trong `all` + `level_options`; không gửi thì `all`; giá trị lạ là 422 `invalid_query`. `data.level` trả cấp đã dùng.
- **FR-005**: Mã ô của cấp khác `all` là `<scope>.<role>.<level>`; của `all` giữ `<scope>.<role>`. `display` do `suppression_for` quyết theo n của ô.
- **FR-006**: Nguồn giả phục vụ `entry` và `all` cho `all`, `ai_ml`, `backend`; cấp khác trả `unknown_cell`.
- **FR-007**: Web có bộ chọn cấp bậc, mặc định `entry`; đổi cấp gọi lại API với cả `role` và `level`, bỏ response muộn, bảng và biểu đồ dùng cùng envelope. Nhãn tiếng Việt ở `web/lib/labels.ts`, khớp config.
- **FR-008**: `docs/api/openapi.json` và `docs/api/envelope-meta.md` mô tả `level`, `data.level` và mã ô theo cấp.

### Key Entities

- **LevelOption**: mã cấp lọc được: `all`, một nhóm (`entry`) hoặc một cấp (`intern` … `unknown`).
- **LevelGroup**: nhóm cấp trong config; thành viên rời nhau nên n của nhóm là tổng n của thành viên.
- **Ô theo cấp**: (snapshot, vai trò, cấp lọc, phạm vi) với `n` và `seniority_mix`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Mở bản đồ thấy cấp `entry` được chọn và số của `entry`; một lần bấm đổi cấp thì bảng và biểu đồ cùng đổi.
- **SC-002**: Với mọi (vai trò, cấp), tổng tỷ trọng thành phố bằng 1 và n của ô nhóm bằng tổng n của các cấp thành viên.
- **SC-003**: `uv run pytest -q`, `npm run test`, các cổng `check_gates.py`, `ruff`, `alembic heads` (một head) xanh; hai lần chạy `-m determinism` với `PYTHONHASHSEED=0` và `1` cho cùng kết quả.

## Assumptions

- Giá trị mặc định `entry` là của #134; web giữ hằng `DEFAULT_LEVEL` trong `web/lib/labels.ts` (web không đọc config), và test đối chiếu nhãn và thứ tự với `config/rules.toml`.
- Tỷ trọng thành phố của một cấp là n thành phố ở cấp đó chia n toàn quốc ở cấp đó, đúng công thức của bản đồ mọi cấp.
- Tỷ trọng mô hình làm việc (remote, hybrid) là #164, không nằm ở đây.
- Issue GitHub #163 là spec sản phẩm. Thư mục này là SDD để implement.

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json`, `haido_api/schemas/market.py` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#139 AC2)

Sửa file chung với issue này (`tools/gates/check_gates.py`, `tools/gates/deferred.json`, test của cổng): cổng FR-22 thêm probe tín hiệu và câu nhận định, mục `FR-22` rời sổ hoãn (sổ nay `{}`). Hành vi và AC của issue này không đổi.

**Đợt 2026-12-08 (#125):** #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `posting-check`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `config/rules.toml`, `docs/api/openapi.json`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_core/db/tables.py` (thêm bảng `stat_posting_distributions`); `haido_core/db/snapshot_store.py` (`replace_stats` nhận thêm `posting_distributions` (xóa, kiểm tổng, ghi cùng transaction)); `haido_core/steps/aggregate.py` (bước `aggregate` ghi thêm phân bố số năm và số kỹ năng của ô); `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)); `tests/db/test_dat20_stat_tables.py` (head Alembic 0017 → 0018); `tests/db/test_fr33_stat_city_shares_level.py` (head Alembic 0017 → 0018). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
