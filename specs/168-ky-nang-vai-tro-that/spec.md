# Feature Specification: Tỷ lệ kỹ năng theo vai trò, số thật

**Feature Branch**: `gh-168-ky-nang-vai-tro-that`

**Created**: 2026-11-17

**Status**: Implemented, đã sửa theo review 2026-11-17, chờ merge. Đợt 2026-12-07 (#115, review fixes): #115 sửa 3 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); test riêng của issue này không đổi; hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117): #117 sửa 3 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#118): #118 sửa 3 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#168](https://github.com/Dyuedu/HaiDoIT/issues/168) — For one skill, the API returns each role's share of entry-level postings that mention it (rates from #101). Phục vụ story #113. Hình response, bản giả và kiểm `Envelope` do #166 định; bảng `stat_skill_rates` do #101 ghi.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Xếp hạng vai trò theo tỷ lệ tin entry-level nhắc kỹ năng (Priority: P1)

`GET /api/v1/skill-roles?skill=<mã>` với `HAIDO_MARKET_SOURCE_SKILL_ROLES=stat` trả mỗi vai trò của `config/rules.toml` một dòng, tỷ lệ lấy từ `stat_skill_rates` của snapshot đọc được mới nhất, xếp từ cao xuống thấp.

**Why this priority**: AC 1 của #168; nền cho story #113.

**Independent Test**: `tests/api/test_fr09_skill_roles_stat.py` (Postgres thật), `tests/api/test_ad17_meta_nguon_stat.py`.

**Acceptance Scenarios**:

1. **Given** vai trò đủ mẫu có tỷ lệ 0.9, 0.5, 0.5 và 0, **When** gọi, **Then** các dòng `shown` đứng trước, theo tỷ lệ giảm dần rồi mã vai trò; dòng `null_data` đứng sau. (AC 1)
2. **Given** vai trò đủ mẫu mà không tin entry-level nào nhắc kỹ năng, **Then** `share.value = 0`, `display = shown`. (AC 1)
3. **Given** snapshot `published` hoặc `partial` mới nhất có nguồn và có hàng tỷ lệ; snapshot `open`, thiếu nguồn hoặc cũ hơn bị bỏ, **When** gọi, **Then** dùng snapshot đó và ghi trạng thái. (AC 1)
4. **Given** hàng `role = all`, `seniority = all` của kỹ năng có `n_with > 0` (kể cả khi chỉ cấp khác entry nhắc), **Then** `data.mentioned = true`; `n_with = 0` thì `false`. (AC 1, AC 4 của #113)
5. **Given** mỗi dòng, **Then** `share.cell_id = vn.<role>.entry`, `kind = skill_rate`, và `meta.cells[cell_id]` có `n` của `stat_cells`, `seniority_mix`, `n_by_measure.skill_count = n_scanned`. (AC 1)

---

### User Story 2 - Vai trò dưới 30 tin nói "chưa đủ dữ liệu (X/30)" (Priority: P1)

**Why this priority**: AC 2 của #168.

**Independent Test**: `tests/api/test_fr09_skill_roles_stat.py`.

**Acceptance Scenarios**:

1. **Given** vai trò có `n_scanned` dưới 30, **Then** `share.display = null_data`, `value = null`, và X là `meta.cells[cell_id].n_by_measure.skill_count` (ô có `insufficient_by_measure.skill_count = true`). (AC 2)
2. **Given** vai trò có `n` của ô từ 30 trở lên nhưng `n_scanned` dưới 30, **Then** vẫn `null_data` với X là `n_scanned`, không phải `n`. (AC 2)
3. **Given** vai trò không có ô entry ở snapshot, **Then** vẫn có một dòng `null_data`, `n = 0`, `skill_count = 0`. (AC 2)
4. **Given** nhiều dòng `null_data`, **Then** theo X giảm dần rồi mã vai trò. (AC 1, AC 2; `Envelope` kiểm qua `SkillRolesData.check_against_meta`)

---

### User Story 3 - Lỗi và dữ liệu hỏng không thành số giả (Priority: P2)

**Independent Test**: `tests/api/test_fr09_skill_roles_stat.py`, `tests/deploy/test_gh166_*`, `tests/deploy/test_gh309_*`.

**Acceptance Scenarios**:

1. **Given** chưa có snapshot đọc được, **Then** 404 `unknown_cell` không có ngày snapshot.
2. **Given** kỹ năng trong bộ từ vựng nhưng snapshot không có hàng nào của nó, **Then** 404 `unknown_cell` kèm ngày snapshot. Mã ngoài bộ từ vựng vẫn 404 `unknown_skill`, sai định dạng 422. `StatMarket.skill_roles` tự kiểm bộ từ vựng và ném `UnknownSkill` trước khi mở kết nối (không chỉ dựa vào route).
3. **Given** `n_scanned` lớn hơn `n` của ô entry, **Then** lỗi 500 (`RuntimeError` nêu snapshot và vai trò), không trả số.
4. **Given** một vai trò có `n_with > 0` ở cấp entry mà hàng `role = all`, `seniority = all` của kỹ năng có `n_with = 0`, **Then** lỗi 500 (`RuntimeError` nêu kỹ năng và snapshot), không để validator trả 500 không ngữ cảnh.
5. **Given** mọi lần gọi, **Then** SQL chỉ đọc `stat_*` và `snapshots` theo khóa; không `job_*`, không `count(`, `sum(`, `avg(`, `group by` (AD-7).
6. **Given** `deploy/compose.prod.yml`, **Then** `HAIDO_MARKET_SOURCE_SKILL_ROLES = stat`; compose local giữ `fake`.

### Edge Cases

- `mentioned = true` mà mọi dòng hiện đều 0: hợp lệ (tin nhắc ở cấp khác hoặc ở ô bị ẩn).
- Hàng `role = all` ở cấp `entry` không phải dòng của vai trò nào: bị bỏ, và không bao giờ là nguồn của `mentioned`.
- `n_scanned` đúng bằng `min_sample` thì hiện giá trị (`shown`); thiếu 1 thì `null_data`.
- Snapshot mới hơn không có hàng `stat_sources` bị bỏ, dùng snapshot cũ hơn; `sources_failed` của snapshot `partial` chuyển nguyên vào `meta`.
- Kỹ năng không có hàng ở ô entry của một vai trò: `n_scanned` = 0 cho vai trò đó (`null_data`).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `StatMarket.skill_roles` đọc một truy vấn `stat_skill_rates` theo `(snapshot_id, skill)`, phạm vi `vn`, nhánh `all`, số năm `any`, cấp `entry` và `all`, cộng `stat_cells` ô entry của mọi vai trò (`_national_cells`).
- **FR-002**: `display` do `suppression_for(SKILL_RATE, n_scanned)` quyết; `value` là `rate` đã ghi, không chia lại.
- **FR-003**: Thứ tự dòng như `FakeMarket.skill_roles`.
- **FR-004**: Production đặt `stat` (đã có từ #166).

## Success Criteria *(mandatory)*

- **SC-001**: `uv run pytest -q` xanh (Postgres thật); cổng AD-7 và AD-17 xanh.

## Assumptions

- X trong "X/30" là `n_scanned` của hàng entry (`skill_count`), theo quyết định của #166. Ngày 2026-11-19, AC 2 của #168 và AC 3 của #113 được sửa cho khớp (người dùng chọn): "A role with fewer than 30 entry-level postings that could be read for skills says \"not enough data (X/30)\"". Code không đổi.
- Cỡ mẫu theo vai trò đọc từ hàng của chính kỹ năng đang xem; `aggregate` ghi cùng `n_scanned` ở mọi hàng của một ô (#101), nên đủ.
- Bản giả và web không đổi.
- Quyết định của #166 "stat luôn 404 đến #168" là trạng thái chuyển tiếp; nay thay bằng số thật (xem `specs/166-*` đợt 2026-11-17).

- Đợt 2026-12-08 (#387, #388, #389): sửa `config/rules.toml`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
