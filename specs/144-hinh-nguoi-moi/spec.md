# Feature Specification: Hình response của màn người mới và dữ liệu giả

**Feature Branch**: `gh-144-hinh-nguoi-moi`

**Created**: 2026-11-11

**Status**: Implemented, chờ merge. Đợt 2026-12-07 (#115, review fixes): #115 sửa 12 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); test riêng của issue này không đổi; hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117): #117 sửa 12 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117, web): #117 sửa 1 file web mà issue này từng đụng (chỉ thêm; chi tiết ở plan.md và tdd.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117, fixture web): #117 thêm bốn ca `skill-pairs` vào `tests/api/test_ad17_web_fixtures.py` (chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#118): #118 sửa 10 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `haido_core/domain/envelope.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#144](https://github.com/Dyuedu/HaiDoIT/issues/144) — Agree the newcomer-view response shape and add fake data. Phục vụ story #110 (US-A1: thấy vai trò nào còn nhận người mới).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Một hình response cho cả màn hình và bước đếm (Priority: P1)

Người làm màn người mới (#147) và người làm bước đọc/trả số thật (#145, #146) dựng trên cùng một hình: `GET /api/v1/newcomer-roles` trả mỗi vai trò một dòng, có số tin entry-level, tỷ lệ trong số tin của vai trò, và n.

**Why this priority**: AC thứ nhất của #144. Nếu hai bên tự đoán hình thì màn hình chạy trên dữ liệu giả nhưng vỡ khi nối số thật.

**Independent Test**: `tests/api/test_fr37_newcomer_roles.py` kiểm schema và route; `tests/api/test_ad17_routes.py` kiểm route mới trả Envelope.

**Acceptance Scenarios**:

1. **Given** API chạy với nguồn giả, **When** gọi `GET /api/v1/newcomer-roles`, **Then** body là `Envelope[NewcomerRolesData]`; mỗi dòng có `role`, `total_cell_id`, `entry_cell_id`, `share`.
2. **Given** một dòng, **When** tra `meta.cells[entry_cell_id].n` và `meta.cells[total_cell_id].n`, **Then** ra số tin entry-level và n của vai trò; `share.cell_id` là `total_cell_id`.
3. **Given** `share` có `kind` khác `level_share`, `share.cell_id` khác `total_cell_id`, hai ô trùng nhau, hoặc vai trò lặp, **When** dựng `NewcomerRolesData`, **Then** lỗi.
4. **Given** vai trò có n < 30, **When** API trả, **Then** `share.display = null_data`, `share.value = null`; số tin entry-level và n vẫn có ở `meta.cells`.
5. **Given** `level_share` dưới ngưỡng, **When** gọi `suppression_for`, **Then** ra `null_data` (không hiện mờ như tỷ trọng thành phố).

---

### User Story 2 - Dữ liệu giả có sẵn cho màn hình (Priority: P1)

Màn người mới đọc được dữ liệu giả đúng hình ngay hôm nay, qua proxy `/api` khi API chạy nguồn `fake`, và qua fixture khi chạy test web.

**Why this priority**: AC thứ hai của #144. #147 phải dựng được từ ngày đầu, trước khi #145, #146 có số thật.

**Independent Test**: `tests/api/test_fr37_newcomer_roles.py` kiểm nội dung dữ liệu giả; `tests/api/test_ad17_web_fixtures.py` so fixture web với response; `web/tests/fr37-newcomer-roles-fixture.test.ts` kiểm fixture khớp kiểu TypeScript.

**Acceptance Scenarios**:

1. **Given** dữ liệu giả, **When** so tập vai trò với `roles` của `config/rules.toml`, **Then** đúng bằng nhau.
2. **Given** mỗi dòng, **When** cộng `intern`, `fresher`, `junior` trong `seniority_mix` của ô vai trò, **Then** bằng n của ô entry-level, và không vượt n của vai trò; dòng có số thì `share.value` bằng số entry-level chia n.
3. **Given** dữ liệu giả, **When** liệt kê trường hợp, **Then** có vai trò đủ mẫu, vai trò dưới 30 tin, vai trò đủ mẫu có 0 tin entry-level, và vai trò không có tin nào.
4. **Given** response, **When** đọc thứ tự dòng, **Then** dòng có tỷ lệ đứng trước, xếp theo số entry-level giảm dần rồi theo mã; dòng `null_data` đứng sau theo cùng quy tắc.
5. **Given** `web/tests/fixtures/newcomer-roles.json`, **When** so với response của API giả, **Then** giống hệt.

---

### Edge Cases

- Vai trò không có tin nào (n = 0): vẫn có dòng, `share` là `null_data`, ô entry-level có n = 0 và `seniority_mix` rỗng.
- Vai trò đủ mẫu nhưng 0 tin entry-level: `share.value = 0`, `display = shown`; màn hình hiện 0 và giữ vai trò trong danh sách.
- Nguồn `stat`: đến #145, #146 (2026-11-12) `StatMarket.newcomer_roles` trả 404 `unknown_cell`. Từ #145, #146 nó trả số thật cùng hình này, chỉ còn 404 khi chưa có snapshot đọc được; prod đặt nguồn `stat` (`specs/146-tra-so-nguoi-moi/`).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `GET /api/v1/newcomer-roles` không nhận tham số và trả `Envelope[NewcomerRolesData]`.
- **FR-002**: `NewcomerRolesData` có `levels` (các cấp bậc tính là entry-level: `intern`, `fresher`, `junior`) và `rows`, mỗi vai trò một dòng.
- **FR-003**: Số tin entry-level là `meta.cells[entry_cell_id].n`; n của vai trò là `meta.cells[total_cell_id].n`. Không có số nào đứng ngoài `Stat` hay `meta` (AD-17).
- **FR-004**: `share` là `Stat` có `kind = level_share` và `cell_id = total_cell_id`. `suppression_for` cho `level_share` dưới ngưỡng ra `null_data`.
- **FR-005**: Thứ tự dòng do máy chủ quyết như Scenario 2.4; web không tự sắp xếp hay tính toán (AD-22).
- **FR-006**: Phép có biến chọn nguồn riêng `HAIDO_MARKET_SOURCE_NEWCOMER_ROLES`, mặc định `fake`.

### Key Entities

- **Dòng vai trò người mới**: `role`, `total_cell_id`, `entry_cell_id`, `share`.
- **Ô entry-level**: `vn.<role>.entry`, n bằng tổng Intern/Fresher/Junior trong `seniority_mix` của ô `vn.<role>`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `uv run pytest tests/api tests/domain -q` xanh.
- **SC-002**: `cd web && npm test` xanh, có `tests/fr37-newcomer-roles-fixture.test.ts`.
- **SC-003**: `docs/api/openapi.json` và `docs/api/envelope-meta.md` mô tả route mới.

## Assumptions

- Entry-level là Intern, Fresher, Junior, theo FR-37 ("tỷ lệ tin Intern/Fresher/Junior trong từng vai trò") và theo ô `vn.backend.entry` đã có trong bản giả.
- Tên route `newcomer-roles` theo tên màn hình của #110. Mã vai trò lấy từ `config/rules.toml`.

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json`, `haido_api/schemas/market.py` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi.

**Đợt 2026-12-08 (#125):** #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `posting-check`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `config/rules.toml`, `docs/api/openapi.json`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
