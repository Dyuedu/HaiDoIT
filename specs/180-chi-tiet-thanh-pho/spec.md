# Feature Specification: Hình response chi tiết thành phố và số giả

**Feature Branch**: `gh-180-chi-tiet-thanh-pho`

**Created**: 2026-12-03

**Status**: Implemented, chờ review và merge. Đợt 2026-12-07 (#115, review fixes): #115 sửa 12 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); test riêng của issue này không đổi; hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117): #117 sửa 13 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117, web): #117 sửa 1 file web mà issue này từng đụng (chỉ thêm; chi tiết ở plan.md và tdd.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117, fixture web): #117 thêm bốn ca `skill-pairs` vào `tests/api/test_ad17_web_fixtures.py` (chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#118): #118 sửa 11 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `haido_core/domain/envelope.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#180](https://github.com/Dyuedu/HaiDoIT/issues/180) — Agree the city-detail response shape and add fake data. Phục vụ story #116 (màn "Thành phố": cơ cấu vai trò, tỷ lệ entry-level, tỷ lệ remote/hybrid). Số thật là #181 (xem `specs/181-chi-tiet-thanh-pho-that/`); màn là #182.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Một response cho một thành phố, cùng snapshot với bản đồ (Priority: P1)

`GET /api/v1/city-detail?city=<mã>&level=<mã, mặc định entry>&years=<mã, mặc định any>&role=<mã, tùy chọn>` trả `Envelope{data, meta}` cho đúng một thành phố; nguồn giả đọc `city_detail` trong `haido_api/fixtures/fake_market.json`.

**Why this priority**: AC 1 của #180; nền cho #181 và #182.

**Independent Test**: `tests/api/test_fr34_city_detail.py` (không cần DB), `tests/api/test_ad17_routes.py`, `tests/api/test_ad17_meta_nguon_stat.py`.

**Acceptance Scenarios**:

1. **Given** `city=ha_noi`, **When** gọi không `level`, **Then** `data.level = entry` (DEC-8), `years = any`, `role = null`, `total_cell_id = ha_noi.all.entry`; `data` có `roles`, `entry_share`, `work_model`; response qua `Envelope[CityDetailData]`. (AC 1)
2. **Given** bản giả, **Then** `meta` như `city-shares`: `snapshot_date`, `sources`, `sources_failed`, `thresholds` (kèm `theta_version`), `coverage_notes`, và `cells` có `n`, `seniority_mix` cho mọi ô mà `data` dùng. (AC 1)
3. **Given** `level` hoặc `years` khác mặc định, **Then** mã ô theo quy ước của `city-shares`: `<phạm vi>.<vai trò>[.<cấp>][.y<N>]`. (AC 1)
4. **Given** web, **Then** có kiểu, bộ kiểm hợp đồng, hàm gọi và hàm lấy đường dẫn hồ sơ kỹ năng trong `web/lib/city-detail.ts`; fixture của web bằng đúng response của API giả. (AC 2)

---

### User Story 2 - Vai trò dưới 30 tin mờ như trên bản đồ (Priority: P1)

**Why this priority**: AC "A role under 30 postings is dimmed as on the map" của story #116; hình để #181 làm AC 2.

**Independent Test**: `tests/api/test_fr34_city_detail.py`.

**Acceptance Scenarios**:

1. **Given** vai trò có `n` dưới `min_sample`, **Then** `share.kind = composition_share`, vẫn có `value`, `display = low_sample_shown` (do `suppression_for`, NFR-8). (story #116)
2. **Given** các vai trò, **Then** `roles[]` theo `n` giảm dần rồi mã vai trò; vai trò 0 tin bị bỏ. Schema kiểm thứ tự và `share = n / n tổng` qua `check_against_meta`.

---

### User Story 3 - Tỷ lệ người mới và kiểu làm việc (Priority: P1)

**Why this priority**: AC của story #116: tỷ lệ entry-level, tỷ lệ remote/hybrid, tin không nêu kiểu làm việc không phải onsite.

**Independent Test**: `tests/api/test_fr34_city_detail.py`.

**Acceptance Scenarios**:

1. **Given** bộ lọc `entry`, **Then** `entry_share` (`level_share`) là `n` ô `entry` chia `n` ô mọi cấp của thành phố (mọi vai trò), kèm `entry_cell_id` và `all_cell_id`; bộ lọc cấp không đổi mẫu số.
2. **Given** kiểu làm việc đo đủ mẫu, **Then** `remote`, `hybrid`, `onsite`, `unstated` cộng bằng 1; `unstated` không bao giờ cộng vào `onsite`; `meta.cells[cell_id].n_by_measure.work_model_stated` là số tin có ghi.
3. **Given** số tin có ghi dưới `min_sample` (29 là ẩn, 30 là hiện), **Then** `remote`, `hybrid`, `onsite` là `null_data`, `unstated` vẫn có giá trị, và X của "chưa đủ dữ liệu (X/30 ...)" là `work_model_stated`.
4. **Given** ô chưa đo kiểu làm việc, **Then** `work_model.status = not_measured`, bốn tỷ trọng, `note` và `mostly_unstated` là `null`.
5. **Given** `role=<mã>`, **Then** `work_model` đọc ô của vai trò đó; `roles[]` không đổi.
6. **Given** `work_model.status = measured`, **Then** `note = unstated_not_onsite` luôn có (lưu ý cố định: nhiều tin không ghi kiểu làm việc; "không ghi" không có nghĩa là làm tại văn phòng) và `mostly_unstated` là `true` đúng khi `unstated * 2 > n` (đúng một nửa là `false`).
7. **Given** snapshot thiếu ô mọi cấp hoặc ô `entry` của thành phố, **Then** `entry_share` là `null_data` (không ném lỗi); ô `entry` nhiều tin hơn ô mọi cấp vẫn là dữ liệu hỏng.
8. **Given** `status = measured`, **Then** `meta.cells[work_model.cell_id].n_by_measure.work_model_stated` bắt buộc có (Envelope và web cùng kiểm); web kiểm thêm bốn tỷ trọng cộng bằng 1 (sai số 1e-9) khi cùng hiện và tỷ trọng vai trò không quá 1.
9. **Given** bản đồ bấm được `ho_chi_minh`, `remote`, `abroad`, `unknown`, **Then** bản giả có mục `city_detail` ở cấp `entry` cho cả bốn.

---

### User Story 4 - Mã sai và thành phố không có số (Priority: P2)

**Independent Test**: `tests/api/test_fr34_city_detail.py`, `tests/deploy/test_gh180_*`, `tests/deploy/test_gh309_*`.

**Acceptance Scenarios**:

1. **Given** mã thành phố, vai trò, cấp hoặc số năm ngoài `config/rules.toml`, hoặc thiếu `city`, **Then** 422 `invalid_query`.
2. **Given** thành phố hợp lệ không có mục trong fixture (`quang_ninh`), hoặc `role` không có tin ở thành phố, **Then** 404 `unknown_cell` kèm `snapshot_date`.
3. **Given** `deploy/compose.prod.yml`, **Then** `HAIDO_MARKET_SOURCE_CITY_DETAIL = stat`; prod không bao giờ dựng nguồn giả (#309).

### Edge Cases

- Hai vai trò cùng `n`: theo mã vai trò.
- `n` đúng bằng `min_sample` là `shown`; thiếu 1 là `low_sample_shown` (vai trò) hoặc `null_data` (kiểu làm việc).
- `level = all`: ô mọi cấp và `total_cell_id` là cùng một ô; `entry_share` vẫn đọc ô `entry`.
- `entry_share` khi thiếu ô: `null_data`, ô thiếu ghi ở meta với `n = 0` (khi thiếu ô entry thì `share.cell_id` là `entry_cell_id`, để Envelope khớp ngưỡng mẫu).
- `role=all` không phải mã hợp lệ của tham số `role`; bỏ trống mới là mọi vai trò.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Route `GET /api/v1/city-detail`, nguồn `city_detail` (`HAIDO_MARKET_SOURCE_CITY_DETAIL`), `MarketReadModel.city_detail`.
- **FR-002**: `haido_api/city_detail.build_city_detail` dựng response từ số đếm thô; bản giả và bản thật (#181) cùng gọi hàm này.
- **FR-003**: Kind mới `work_model_share` (cỡ mẫu là `n_by_measure.work_model_stated`, dưới ngưỡng là `null_data`); Envelope kiểm `display` theo cỡ mẫu đó.
- **FR-004**: Không có số đứng riêng ngoài `Stat` (AD-17): số tin có ghi kiểu làm việc nằm ở `meta`, không là trường `data`.
- **FR-005**: Fixture web bằng response API giả (`test_ad17_web_fixtures.py`); `docs/api/envelope-meta.md` và `docs/api/openapi.json` cập nhật.

## Success Criteria *(mandatory)*

- **SC-001**: `uv run pytest -q`, `uv run ruff check .`, cổng, `npx vitest run`, `npx tsc --noEmit`, `npx eslint .` xanh.

## Assumptions

- Quyết định thiết kế đã được người dùng duyệt (không mở lại): chọn snapshot bằng đúng `_latest_readable` của `city-shares`; `entry_share` tính trên ô mọi cấp; kiểu làm việc theo ngưỡng "chỉ đếm tin có trường" (FR-30).
- `stated_n` của thiết kế là `meta.cells[cell_id].n_by_measure.work_model_stated`, không là trường của `data`: Envelope (AD-17) cấm số đứng riêng ngoài `Stat`, và cỡ mẫu của phép đo đã có chỗ ở `meta` (như `skill_count`).
- `entry_share` dùng cùng mốc `years` với bộ lọc (ô mọi cấp và ô entry đều có ở mọi mốc); chỉ cấp lọc bị bỏ qua.
- Lưu ý kiểu làm việc là một mã cố định `unstated_not_onsite`, luôn có khi đã đo (thiết kế đã duyệt, đợt review 2026-12-03); luật nửa số tin là boolean `mostly_unstated` riêng để màn nhấn mạnh.
- `remote` và `abroad` chỉ có chi tiết ở bản giả: snapshot giả của `city-shares` ghi `n = 0` cho hai nơi này ở cấp `entry`.
- Màn là #182; web ở đây chỉ có kiểu và hàm gọi.

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json`, `haido_api/schemas/market.py` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi.

**Đợt 2026-12-08 (#125):** #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `posting-check`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `config/rules.toml`, `docs/api/openapi.json`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
