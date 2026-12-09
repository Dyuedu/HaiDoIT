# Feature Specification: Hình response của toàn cảnh thị trường và dữ liệu giả

**Feature Branch**: `gh-327-tong-quan-thi-truong`

**Created**: 2026-11-19

**Status**: Implemented, chờ merge. Đợt 2026-12-07 (#115, review fixes): #115 sửa 8 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); test riêng của issue này không đổi; hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117): #117 sửa 9 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#118): #118 sửa 9 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#327](https://github.com/Dyuedu/HaiDoIT/issues/327) — Agree the market-overview response shape and add fake data. Task phục vụ story #326.

## Bối cảnh

Mockup Insights (2026-11-19) cần tỷ trọng theo cấp bậc, vai trò, nơi làm việc và số năm kinh nghiệm. Mockup tự chia các số đó trên trình duyệt; AD-22 không cho web tính số. Issue này đặt một route trả mọi tỷ trọng đã tính, kèm bản giả cho web dựng màn.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Một envelope cho cả toàn cảnh (Priority: P1)

**Independent Test**: `tests/api/test_ad22_market_overview.py`.

**Acceptance Scenarios**:

1. **Given** số đếm của một snapshot, **When** dựng toàn cảnh, **Then** có tỷ lệ từng cấp (`intern`…`lead`, `unknown`), tỷ lệ người mới, tỷ trọng từng vai trò kèm tỷ lệ cấp và tỷ lệ người mới của nó, Hà Nội/TP.HCM của từng vai trò, bảy nơi làm việc và bảy mốc số năm; mọi số đếm nằm ở `meta.cells`. (AC 1)
2. **Given** vai trò, **When** API trả, **Then** nhiều tin trước, cùng số tin thì theo mã, `other` ở cuối; nơi và mốc số năm theo thứ tự cố định. (AC 2)
3. **Given** vai trò dưới 30 tin, **When** dựng, **Then** tỷ lệ cấp và tỷ lệ người mới là `null_data`, tỷ trọng của vai trò là `low_sample_shown`. (AC 3)
4. **Given** các mốc số năm, **When** dựng, **Then** các phần (`0`, `1`, `2`, `3`, `4-5`, `over_5`, `none`) cộng lại bằng `n` toàn quốc; mốc giảm hay tổng vượt `n` là lỗi. (AC 1)
5. **Given** API chạy bản giả, **When** gọi `GET /api/v1/market-overview`, **Then** 200 với envelope hợp lệ và bằng đúng `web/tests/fixtures/market-overview.json`. (AC 4, AC 5)

### Edge Cases

- Ô gộp `big_cities.all`, `other_provinces.all`, `vn.all.years_<mã>` không có hàng riêng trong `stat_cells`; `n` của chúng là tổng các ô thành phần.
- Bản giả có tổng `n` của các vai trò (3.502) khác `n` toàn quốc (3.586), nên tỷ trọng vai trò của bản giả không cộng đủ 100%. Bản thật thì cộng đủ vì mỗi tin có đúng một vai trò.

## Requirements *(mandatory)*

- **FR-001**: Hàm thuần `build_market_overview` (`haido_api/market_overview.py`) là chỗ duy nhất chia số; nguồn giả và nguồn thật cùng gọi.
- **FR-002**: Mỗi `Stat` trỏ tới ô mà `Envelope` dùng để kiểm hiển thị: tỷ trọng cấu phần trỏ tới ô của phần, tỷ lệ cấp bậc trỏ tới ô của cả nhóm.
- **FR-003**: Route đọc nguồn của `newcomer_roles`, không thêm biến môi trường mới.
- **FR-004** (đợt 2): Thứ hạng cấp, thứ hạng vai trò theo từng cấp và theo tỷ lệ người mới do máy chủ xếp (`levels_by_size`, `roles_by_level`, `roles_by_entry_share`).

## Ngoài phạm vi

- Bản thật: #328. Màn web: #329, #330.

## Success Criteria *(mandatory)*

- **SC-001**: `uv run pytest -q` xanh; `docs/api/openapi.json` sinh lại khớp code.

Đợt 2026-12-08 (#326): response thêm `data.experience_open` và `data.city_lead` (máy chủ so ngưỡng 40% và so Hà Nội / TP.HCM cho câu nhận định). Các trường cũ và AC của issue này không đổi.

**Đợt 2026-12-08 (#125):** #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `docs/api/openapi.json`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
