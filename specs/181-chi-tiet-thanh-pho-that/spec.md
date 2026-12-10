# Feature Specification: Chi tiết thành phố, số thật

**Feature Branch**: `gh-180-chi-tiet-thanh-pho` (chung nhánh với #180)

**Created**: 2026-12-03

**Status**: Implemented, chờ review và merge. Đợt 2026-12-07 (#115, review fixes): #115 sửa 11 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); test riêng của issue này không đổi; hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117): #117 sửa 13 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117, web): #117 sửa 1 file web mà issue này từng đụng (chỉ thêm; chi tiết ở plan.md và tdd.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117, fixture web): #117 thêm bốn ca `skill-pairs` vào `tests/api/test_ad17_web_fixtures.py` (chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#118): #118 sửa 11 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `haido_core/domain/envelope.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#181](https://github.com/Dyuedu/HaiDoIT/issues/181) — Return one city's role mix and work-model share. Phục vụ story #116. Hình response, bản giả và kiểm `Envelope` do #180 định (xem `specs/180-chi-tiet-thanh-pho/spec.md`); cột kiểu làm việc của `stat_cells` do #164 ghi.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Số thật cùng snapshot với bản đồ (Priority: P1)

`GET /api/v1/city-detail` với `HAIDO_MARKET_SOURCE_CITY_DETAIL=stat` đọc `stat_cells` của thành phố ở snapshot mà `city-shares` chọn cho cùng cấp và số năm.

**Why this priority**: AC 1 của #181.

**Independent Test**: `tests/api/test_fr34_city_detail_stat.py` (Postgres thật), `tests/api/test_ad17_meta_nguon_stat.py`.

**Acceptance Scenarios**:

1. **Given** hai snapshot, snapshot mới hơn không có hàng của cấp `entry`, **When** gọi `city-detail?level=entry` và `city-shares?level=entry`, **Then** cả hai ra cùng `snapshot_date` (snapshot cũ); với `level=all` cả hai ra snapshot mới. (AC 1)
2. **Given** snapshot `open` hoặc thiếu `stat_sources`, **Then** bị bỏ như ở `city-shares`. (AC 1)
3. **Given** snapshot đọc được, **Then** `data` đúng hình của #180, `meta.sources`, `sources_failed`, `thresholds.theta_version`, `coverage_notes`, `cells[...].n`, `seniority_mix` lấy từ `stat_*`. (AC 1)

---

### User Story 2 - Vai trò dưới 30 tin đánh dấu mẫu nhỏ (Priority: P1)

**Why this priority**: AC 2 của #181.

**Independent Test**: `tests/api/test_fr34_city_detail_stat.py`.

**Acceptance Scenarios**:

1. **Given** vai trò có `n` của ô thành phố × vai trò dưới 30, **Then** `share.display = low_sample_shown`, vẫn có `value` = `n` ô chia `n` ô thành phố; vai trò từ 30 trở lên là `shown`. (AC 2)
2. **Given** các vai trò, **Then** `n` giảm dần rồi mã vai trò, hòa theo mã; vai trò 0 tin bị bỏ. (AC 2)

---

### User Story 3 - Tỷ lệ người mới và kiểu làm việc từ cột đã ghi (Priority: P1)

**Independent Test**: `tests/api/test_fr34_city_detail_stat.py`.

**Acceptance Scenarios**:

1. **Given** bộ lọc `entry`, **Then** `entry_share` lấy `n` ô `entry` và `n` ô mọi cấp (cùng mốc số năm, mọi vai trò); `null_data` khi `n` mọi cấp dưới 30.
2. **Given** bốn cột `remote_n`, `hybrid_n`, `onsite_n`, `unstated_n` có giá trị, **Then** `work_model.status = measured`, mỗi tỷ trọng là cột chia `n`, cộng bằng 1; `work_model_stated` ở `meta`.
3. **Given** số tin có ghi dưới 30, **Then** ba kiểu `null_data`, `unstated` hiện; `note = unstated_not_onsite` luôn có và `mostly_unstated` là `true` khi hơn nửa không ghi.
4. **Given** bốn cột NULL, **Then** `not_measured`. **Given** NULL một phần ở ô `work_model` đang đọc, **Then** 500 (dữ liệu hỏng); NULL một phần ở ô vai trò khác không làm hỏng trang.
5. **Given** `role=<mã>`, **Then** `work_model` đọc ô thành phố × vai trò đó.

---

### User Story 4 - Lỗi và AD-7 (Priority: P2)

**Acceptance Scenarios**:

1. **Given** chưa có snapshot đọc được, **Then** 404 `unknown_cell`, `snapshot_date = null`.
2. **Given** thành phố hợp lệ không có ô hoặc `n = 0` ở bộ lọc, hoặc `role` 0 tin ở thành phố, **Then** 404 `unknown_cell` kèm ngày snapshot. Mã sai: 422.
3. **Given** mọi lần gọi, **Then** SQL chỉ đọc `stat_*` và `snapshots` theo khóa; không `job_*`, `count(`, `sum(`, `avg(`, `group by` (AD-7).
4. **Given** `deploy/compose.prod.yml`, **Then** `HAIDO_MARKET_SOURCE_CITY_DETAIL = stat`.

### Edge Cases

- Thiếu ô mọi cấp hoặc ô `entry` của thành phố (snapshot chưa đủ ô): `entry_share` là `null_data`, không phải lỗi 500.
- Ô `entry` nhiều tin hơn ô mọi cấp, hoặc bốn số kiểu làm việc của ô đang đọc không cộng bằng `n`: 500.
- Thành phố `unknown`, `remote`, `abroad` là mã hợp lệ.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `StatMarket.city_detail` chọn snapshot bằng `_latest_readable(conn, level, years)` và đọc một truy vấn `stat_cells` theo `(snapshot_id, scope = thành phố, branch = all, years, seniority ∈ {level, all, entry})`.
- **FR-002**: Dựng response bằng `haido_api.city_detail.build_city_detail` (chung với bản giả); `display` do `suppression_for` quyết.
- **FR-003**: Production, demo và loadtest đặt `stat`.
- **FR-004**: `haido_api/city_detail_read.read_city_cells` là nơi duy nhất của `haido_api` đọc bốn cột kiểu làm việc; kiểm NULL một phần chỉ ở ô `work_model` đang đọc (trong `build_city_detail`).

## Success Criteria *(mandatory)*

- **SC-001**: `uv run pytest -q` xanh (Postgres thật); cổng AD-7 và AD-17 xanh.

## Assumptions

- Phần chung (hình, kind `work_model_share`, mã ô, web, tài liệu) nằm ở `specs/180-chi-tiet-thanh-pho/`.
- Snapshot trước migration 0011 không có số kiểu làm việc: `not_measured`, không đoán.

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json`, `haido_api/schemas/market.py` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi.

**Đợt 2026-12-08 (#125):** #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `posting-check`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `docs/api/openapi.json`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
