# Feature Specification: Trả số tin entry-level, tỷ lệ và n của mỗi vai trò

**Feature Branch**: `gh-145-146-so-nguoi-moi`

**Created**: 2026-11-12

**Status**: Implemented, chờ merge. Cập nhật 2026-11-13 theo #148: thêm cạnh biên entry > n (xem Edge Cases). Không AC nào đổi; phạm vi của AC "Every role is present" được ghi rõ là khi dữ liệu nhất quán (quyết định 2026-11-13). Đợt 2026-12-07 (#115, review fixes): #115 sửa 6 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); test riêng của issue này không đổi; hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117): #117 sửa 5 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#118): #118 sửa 4 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/stat_market.py`, `haido_core/domain/envelope.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#146](https://github.com/Dyuedu/HaiDoIT/issues/146) — Return each role's entry-level count, share, and n. Phục vụ story #110 (US-A1). Dùng phép đọc của #145 (`specs/145-doc-so-tin-entry/`), hình response của #144 (`specs/144-hinh-nguoi-moi/`).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - API trả số thật cho màn người mới (Priority: P1)

`GET /api/v1/newcomer-roles` với nguồn `stat` trả mỗi vai trò của config một dòng, số lấy từ snapshot đã công bố, cùng hình với bản giả của #144. Production đặt nguồn này là `stat`.

**Why this priority**: Hai AC của #146. Màn người mới (#147) dựng trên bản giả; khi bật `stat` thì số thật đến mà màn hình không đổi.

**Independent Test**: `tests/api/test_fr37_newcomer_roles_stat.py`, `tests/deploy/test_gh146_nguoi_moi_doc_snapshot_that.py`.

**Acceptance Scenarios**:

1. **Given** snapshot chỉ có hàng của `backend` và `qa`, **When** gọi route, **Then** có đúng một dòng cho mỗi mã trong `roles` của `config/rules.toml`; vai trò vắng (ví dụ `game`) có entry = 0, n = 0, `share` là `null_data`. (AC 1)
2. **Given** `qa` có 35 tin, không tin nào entry-level, **When** gọi, **Then** entry = 0, n = 35, `share.value = 0`, `display = shown`.
3. **Given** `ui_ux` có 12 tin, 3 entry-level, **When** gọi, **Then** entry = 3, n = 12, `share.value = null`, `display = null_data`, `kind = level_share`, `cell_id = vn.ui_ux`.
4. **Given** `min_sample = 10` trong config, **When** gọi với `ui_ux` như trên, **Then** `share` là `shown` và `meta.thresholds.min_sample = 10`.
5. **Given** năm vai trò có số entry-level khác nhau, một vai trò dưới 30 tin, **When** gọi, **Then** dòng có tỷ lệ đứng trước theo entry giảm dần rồi theo mã; dòng `null_data` đứng sau theo cùng quy tắc.
6. **Given** snapshot `partial` với nguồn `zalo`, `itviec` và `topdev` lỗi, **When** gọi, **Then** `meta.snapshot_date` là ngày snapshot, `snapshot_status = partial`, `sources = [itviec, zalo]`, `sources_failed = [topdev]`. (AC 2)
7. **Given** chưa có snapshot đọc được, **When** gọi, **Then** 404 `unknown_cell`.
8. **Given** `deploy/compose.prod.yml`, **When** đọc biến môi trường của `api`, **Then** `HAIDO_MARKET_SOURCE_NEWCOMER_ROLES = stat`; `compose.local.yml` giữ `fake`.

### Edge Cases

- Vai trò mới thêm vào config sau khi snapshot được công bố: có dòng 0 tin cho tới lượt chạy đêm sau.
- Tỷ lệ chia cho n = 0 không xảy ra: n = 0 luôn dưới ngưỡng nên `null_data`, không tính.
- Ô hỏng, entry > n (thêm 2026-11-13, #148): `StatMarket.newcomer_roles` ném `RuntimeError` nêu mã vai trò và cả hai số, không cắt tỷ lệ về 1; route trả 500 `internal_error` và log. **Quyết định ngày 2026-11-13 (người dùng chọn phương án A):** một ô hỏng làm cả danh sách trả 500, giống ca vai trò đủ mẫu vốn đã 500 trước đó vì `Stat` từ chối tỷ lệ lớn hơn 1. AC "Every role is present" áp dụng khi `stat_cells` nhất quán; dữ liệu hỏng là lỗi nội bộ cần lộ ra, không ẩn riêng dòng hỏng. Test: `test_fr37_ad17_o_hong_*` trong `tests/api/test_fr37_newcomer_roles_stat.py`.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `StatMarket.newcomer_roles` trả `Envelope[NewcomerRolesData]` cùng hình bản giả (#144); `levels` là thành viên nhóm `entry` của `level_groups`.
- **FR-002**: Mỗi mã trong `roles` của config có một dòng; số lấy theo #145, vắng thì 0.
- **FR-003**: `share` = entry / n, `kind = level_share`, `display` do `suppression_for` quyết với `min_sample` của config.
- **FR-004**: Thứ tự dòng do máy chủ quyết như bản giả.
- **FR-005**: `meta` mang ngày, trạng thái snapshot, `stat_sources`, `sources_failed`, ngưỡng và lưu ý độ phủ, như `city-shares`.
- **FR-006**: Production chọn nguồn `stat` cho phép này.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `uv run pytest tests/api/test_fr37_newcomer_roles_stat.py tests/deploy/test_gh146_nguoi_moi_doc_snapshot_that.py -q` xanh.
- **SC-002**: Sau deploy, `GET /api/v1/newcomer-roles` trên prod trả 200 với snapshot mới nhất và 17 dòng.

## Assumptions

- Hình response không đổi so với #144; `docs/api/openapi.json` không cần sinh lại.

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi.

**Đợt 2026-12-08 (#125):** #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#387, #388, #389): sửa `config/rules.toml`, `docs/api/openapi.json`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
