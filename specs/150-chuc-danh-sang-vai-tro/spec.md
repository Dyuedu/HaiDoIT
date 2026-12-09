# Feature Specification: Chức danh gõ vào thành một vai trò, và màn ghi vai trò đã dùng

**Feature Branch**: `gh-111-ho-so-ky-nang`

**Created**: 2026-11-16

**Status**: Implemented, chờ merge. Cập nhật 2026-12-01 (#164): thêm kiểu làm việc (cột `work_model`, bốn số của `stat_cells` (NULL là chưa đo), migration 0011; `classify_version` và `config_version` của `rules.toml` cùng tăng như #283 FR-005); hành vi và AC của issue này không đổi. Đợt 2026-12-07 (#115, review fixes): #115 sửa 11 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); test riêng của issue này không đổi; hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117): #117 sửa 10 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117, fixture web): #117 thêm bốn ca `skill-pairs` vào `tests/api/test_ad17_web_fixtures.py` (chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#118): #118 sửa 11 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#150](https://github.com/Dyuedu/HaiDoIT/issues/150) — Map a typed job title to a role and show which role was used. Phục vụ story #111 (US-A2), AC 1 và 2. Phép 6 (`RuleClassifier`, `haido_core/domain/classify.py`).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Gõ chức danh, thấy vai trò Hải Đồ dùng (Priority: P1)

Một sinh viên mở hồ sơ kỹ năng, gõ "Lập trình viên Java" và bấm tìm. Màn ghi "Hải Đồ dùng vai trò Backend" và ô Vai trò chọn sẵn Backend. Họ đổi sang vai trò khác được.

**Why this priority**: AC 1, 2 của #150; AC 1 của #111.

**Independent Test**: `tests/api/test_fr18_role_for_title.py`, `web/tests/fr18-role-for-title.test.tsx`.

**Acceptance Scenarios**:

1. **Given** chức danh "Java Backend Developer" hoặc "Lập trình viên Java", **When** gọi `GET /api/v1/role-for-title?title=…`, **Then** trả `{"data": {"status": "matched", "role": "backend"}}`. Phép 6 chỉ nhận chức danh, không nhận mô tả. (AC 1)
2. **Given** chức danh khớp, **When** màn nhận kết quả, **Then** màn ghi tên vai trò đã dùng (nhãn tiếng Việt), ô Vai trò chọn vai trò đó, và hồ sơ kỹ năng tải số của vai trò đó. (AC 1)
3. **Given** màn đã có vai trò, **When** người dùng chọn vai trò khác trong ô Vai trò, **Then** hồ sơ tải lại số của vai trò mới. (AC 2)

### User Story 2 - Chức danh không khớp vai trò IT nào (Priority: P1)

**Acceptance Scenarios**:

1. **Given** "Kế toán" (phép 6 ra `không thuộc IT`), **When** gọi, **Then** `{"status": "not_it", "role": null}`. (AC 3)
2. **Given** "Developer", "Kỹ sư phần mềm" (phép 6 ra `Other`), **When** gọi, **Then** `{"status": "generic", "role": null}`: chức danh IT nhưng không chỉ một vai trò. (AC 3)
3. **Given** `not_it` hoặc `generic`, **When** màn nhận kết quả, **Then** màn nói chức danh không khớp vai trò IT nào, hiện danh sách vai trò để chọn, và không hiện con số nào (không tỷ lệ, không n). (AC 3)
4. **Given** chức danh rỗng, chỉ có khoảng trắng, hoặc dài hơn 120 ký tự, **When** gọi, **Then** 422 `invalid_query`; màn không gọi API khi ô trống.

### Edge Cases

- Response không chứa số nên không dùng Envelope (AD-17 chỉ áp cho response có số), như `GET /api/v1/skills`.
- Không ghi chức danh vào log hay response (DoD dòng 9 áp cho văn bản JD; chức danh người dùng gõ xử lý cùng cách).
- Nhãn phép 6 đổi sang mã vai trò qua `report_as` của `config/classify.toml` rồi `[labels.role]` của `config/rules.toml`, đúng cách `aggregate` làm, để vai trò của màn trùng vai trò của số liệu.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `GET /api/v1/role-for-title?title=` trả `{data: {status, role}}`; `status` ∈ `matched`, `generic`, `not_it`.
- **FR-002**: `role` là mã của `config/rules.toml` khi `matched`, `null` khi không.
- **FR-003**: Màn gọi qua proxy `/api/*`; kết quả không khớp không hiện số.

## Success Criteria *(mandatory)*

- **SC-001**: `uv run pytest tests/api -q` và `cd web && npx vitest run` xanh.

## Assumptions

- Vai trò `other` ("Vai trò khác") không phải đích của ô chức danh; người dùng vẫn chọn được nó trong ô Vai trò.

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json`, `haido_api/schemas/market.py` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi.

**Đợt 2026-12-08 (#125):** #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `posting-check`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `config/rules.toml`, `docs/api/openapi.json`, `docs/api/envelope-meta.md`, `tests/api/test_ad17_ordinal_allowlist.py` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
