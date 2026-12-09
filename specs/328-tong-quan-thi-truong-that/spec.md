# Feature Specification: Toàn cảnh thị trường đọc số thật của snapshot

**Feature Branch**: `gh-327-tong-quan-thi-truong` (làm cùng #327)

**Created**: 2026-11-19

**Status**: Implemented, chờ merge. Test Postgres chạy trên CI. Đợt 2026-12-07 (#115, review fixes): #115 sửa 8 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); test riêng của issue này không đổi; hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117): #117 sửa 10 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#118): #118 sửa 10 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#328](https://github.com/Dyuedu/HaiDoIT/issues/328) — Return the market overview from the published snapshot. Task phục vụ story #326.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Số thật, không bảng mới (Priority: P1)

**Independent Test**: `tests/api/test_ad22_market_overview_stat.py` (cần `HAIDO_TEST_DATABASE_URL`).

**Acceptance Scenarios**:

1. **Given** snapshot đã công bố có ô `stat_cells` của mọi vai trò, mọi nơi và các mốc số năm của `vn.all`, **When** gọi `GET /api/v1/market-overview` với nguồn `stat`, **Then** số tin của vai trò, của nơi, của người mới bằng `n` của các ô đó, giống `city-shares` và `newcomer-roles`. (AC 1)
2. **Given** các ô mốc số năm (`years = 0…5`) và `years_unstated`, **When** dựng, **Then** các phần cộng lại bằng `n` toàn quốc. (AC 2)
3. **Given** `deploy/compose.prod.yml`, **When** đọc `HAIDO_MARKET_SOURCE_NEWCOMER_ROLES`, **Then** là `stat`, nên production đọc số thật. (AC 3)
4. **Given** chưa có snapshot nào đọc được, **When** gọi, **Then** 404 `unknown_cell`.

## Requirements *(mandatory)*

- **FR-001**: `StatMarket.market_overview` đọc một lượt các ô cần dùng (`_overview_rows`) rồi gọi `build_market_overview` của #327.
- **FR-002**: Snapshot là bản đã công bố mới nhất có `stat_city_shares` ở cấp `all` (`_latest_readable(conn, "all")`), như bản đồ mọi cấp.

## Success Criteria *(mandatory)*

- **SC-001**: CI chạy `tests/api/test_ad22_market_overview_stat.py` trên Postgres thật và xanh.

Đợt 2026-12-08 (#326): response thêm `data.experience_open` và `data.city_lead` (máy chủ so ngưỡng 40% và so Hà Nội / TP.HCM cho câu nhận định). Các trường cũ và AC của issue này không đổi.

**Đợt 2026-12-08 (#125):** #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `docs/api/openapi.json`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
