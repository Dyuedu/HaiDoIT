# Feature Specification: Endpoint tỷ lệ kỹ năng giả theo vai trò và cấp

**Feature Branch**: `gh-111-ho-so-ky-nang`

**Created**: 2026-11-16

**Status**: Implemented, chờ merge. Đợt 2026-12-07 (#115, review fixes): #115 sửa 10 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); test riêng của issue này không đổi; hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117): #117 sửa 11 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117, fixture web): #117 thêm bốn ca `skill-pairs` vào `tests/api/test_ad17_web_fixtures.py` (chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#118): #118 sửa 11 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `haido_core/domain/envelope.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#149](https://github.com/Dyuedu/HaiDoIT/issues/149) — Extend the fake skill-rate endpoint to role and level. Phục vụ story #111 (US-A2). Bản thật là #151 (GiapPhanQuang).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Màn hồ sơ kỹ năng có số giả cho mọi vai trò (Priority: P1)

Màn hồ sơ kỹ năng (#152) gọi `GET /api/v1/skill-rates?role=&level=&have=` trước khi có tỷ lệ thật. Bản giả trả số cho mọi vai trò của `config/rules.toml` ở cấp `entry` (cấp mặc định, #134) và `all`, gọi tên ô rộng hơn khi ô đã chọn dưới 30 tin, và tự đếm kỹ năng core người dùng đã có.

**Why this priority**: AC 1, 2 của #149. Không có nó thì #152 không có gì để hiện cho hầu hết vai trò mà danh sách người mới (#147) dẫn tới.

**Independent Test**: `tests/api/test_fr19_skill_rates_vai_tro_cap.py`.

**Acceptance Scenarios**:

1. **Given** mỗi vai trò của `config/rules.toml`, **When** gọi `skill-rates` với `level=entry` và `level=all`, **Then** trả 200 và `data.role`, `data.level` là giá trị đã gửi. (AC 1)
2. **Given** `level=khong_co`, **When** gọi, **Then** trả 422 `invalid_query`; cấp hợp lệ mà fixture không có ô thì vẫn 404 `unknown_cell`. (AC 1)
3. **Given** ô đã chọn dưới 30 tin mà ô rộng hơn đủ 30 (Backend · Intern, UI/UX · Entry, DevOps · Entry), **When** gọi, **Then** `data.cell_id` là ô rộng hơn, `meta.cells[cell_id].fallback_label` gọi tên ô đó, và `meta.cells[cell_id].n` ≥ 30. (AC 2)
4. **Given** không ô nào đủ 30 (Data Engineer · Entry), **When** gọi, **Then** `fallback_label` nói cả hai chưa đủ, mọi `rate` là `null_data`, `group` là `null`.
5. **Given** ô đủ mẫu, **When** gọi, **Then** dòng có tỷ lệ đứng trước, tỷ lệ giảm dần, hòa thì theo mã; nhóm khớp θ của `meta.thresholds` (core ≥ θ_core, common ≥ θ_common, còn lại company_specific).
6. **Given** `have=java,sql,git,khong_co_trong_o`, **When** gọi Backend · Entry, **Then** dòng `java`, `sql`, `git` có `have = true`, dòng khác `false`; `data.core_size` là số dòng core, `data.have_core` là số dòng core có `have`.
7. **Given** ô `null_data`, **When** gọi, **Then** `core_size` và `have_core` là `null`.
8. **Given** `have` sai định dạng hoặc quá 200 mã, **When** gọi, **Then** 422, như `learning-path`.

### Edge Cases

- `role` không có trong `config/rules.toml` (`java_backend` cũ của fixture) giữ nguyên hành vi: có ô thì trả, không có thì 404.
- `learning-path` đọc chung `skill_rates` của fixture; thứ tự và nhóm của lộ trình không đổi.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `level` của `skill-rates` là một trong `all` + `level_options` (như `city-shares`, `learning-path`).
- **FR-002**: `have` theo đúng luật của `learning-path` (AD-22): mã snake_case, tối đa 200, loại trùng.
- **FR-003**: `SkillRateRow.have: bool`; `SkillRatesData.core_size`, `have_core: int | null`. Web không đếm (AD-22).
- **FR-004**: Máy chủ quyết thứ tự dòng; web không sắp xếp lại.
- **FR-005**: Fixture có `skill_rates[role].entry` và `.all` cho mọi vai trò của `config/rules.toml`.

## Success Criteria *(mandatory)*

- **SC-001**: `uv run pytest tests/api -q` xanh; `docs/api/openapi.json` sinh lại.

## Assumptions

- Bản thật (#151) theo cùng hình. `StatMarket.skill_rates` hiện vẫn ném `UnknownCell`; chỉ đổi chữ ký để nhận `have`. *(2026-11-17, #151: `StatMarket.skill_rates` đã đọc `stat_skill_rates`; bản thật chỉ trả dòng `core` và `common`, xem `specs/151-ty-le-ky-nang-that/spec.md`. Bản giả và các scenario ở trên không đổi.)*
- Câu `fallback_label` của bản giả viết tay; phép 2 (#106) sinh câu thật cho bản `stat` (2026-11-17).

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json`, `haido_api/schemas/market.py` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi.

**Đợt 2026-12-08 (#125):** #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `posting-check`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `config/rules.toml`, `docs/api/openapi.json`, `docs/api/envelope-meta.md`, `tests/api/test_ad17_ordinal_allowlist.py` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
