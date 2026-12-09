# Feature Specification: Xếp thứ tự lộ trình từ đồ thị đã rà soát và θ

**Feature Branch**: `gh-213-thu-tu-lo-trinh`

**Created**: 2026-12-01

**Status**: Đã làm xong, chờ merge. 2026-12-05 (#371, DEC-14 (người dùng quyết định 2026-12-05, #371)): "đồ thị đã rà soát (#96)" nay là đồ thị trong `learning_path.json`, được rà soát trong PR và kiểm lúc nạp; hành vi `order_path` không đổi. Đợt 2026-12-07 (#115, review fixes): #115 sửa 1 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); test riêng của issue này không đổi; hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117): #117 sửa 1 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#118): #118 sửa 1 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#213](https://github.com/Dyuedu/HaiDoIT/issues/213) - Order the path from the reviewed graph and theta. Task (`type:chore`) phục vụ #121.

**Quyết định thiết kế (đã chốt, không mở lại)**: chủ đề là chặng. Phép 8 `order_path` (#139) là nguồn duy nhất của thứ tự kỹ năng trong lộ trình; khóa `order_key` riêng của API (#212) bị bỏ.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Thứ tự đến từ đồ thị đã rà soát và θ đóng băng (Priority: P1)

**Acceptance Scenarios** (AC1):

1. **Given** một vai trò có đồ thị `requires` đã rà soát (#96), nhóm kỹ năng của snapshot đã so với θ đóng băng (#102) và tỷ lệ, **When** API dựng lộ trình, **Then** thứ tự trong mỗi chủ đề bằng đầu ra của `order_path` cho cùng nút, cạnh, nhóm, tỷ lệ.
2. **Given** hai θ khác nhau cho hai bộ nhóm khác nhau, **When** dựng lộ trình, **Then** nhóm đổi và thứ tự ở mỗi θ vẫn bằng đầu ra `order_path`. Cùng tỷ lệ mà nhóm khác thì thứ tự khác (chứng minh bằng dữ liệu dựng tay, `test_gh213_ac1_doi_nhom_do_theta_doi_thu_tu`). Ở API, test chứng minh θ đổi nhóm và thứ tự luôn bằng `order_path`; nó không chứng minh θ đổi thứ tự, vì trên dữ liệu thật điều đó không xảy ra (xem Giới hạn).
3. **Given** kỹ năng cốt lõi tỷ lệ cao cần một kỹ năng riêng công ty tỷ lệ thấp ở chủ đề trước, **When** dựng, **Then** kỹ năng cần học trước đứng trước (cạnh thắng nhóm và tỷ lệ).
4. **Given** phép 8 xếp một chủ đề sau chủ đề đứng sau nó, hoặc từ chối đầu vào, **When** dựng, **Then** ra `PathGraphError` rõ ràng.

### User Story 2 - Cùng đồ thị, cùng θ, cùng thứ tự (Priority: P1)

**Acceptance Scenarios** (AC2):

1. **Given** cùng đầu vào, **When** xáo thứ tự nút, cạnh, kỹ năng trong chủ đề, **Then** thứ tự không đổi.
2. **Given** `PYTHONHASHSEED` 0 và 1, **When** dựng lộ trình backend, **Then** thứ tự giống nhau.

### Edge Cases

- Nhóm bị ẩn (`None`) và `company_specific` đều là `rare`; tỷ lệ ẩn là 0. Lộ trình ẩn cả đồ thị (không tập nào đủ mẫu) có mọi nút `rare`, rate 0, nên xếp theo mã A-Z.
- Trong cùng một ô, nhóm đơn điệu theo tỷ lệ (θ là ngưỡng trên tỷ lệ), nên đổi θ đổi nhóm của response nhưng thứ tự trong chủ đề chỉ đổi khi nhóm và tỷ lệ không cùng chiều (vd. riêng công ty tỷ lệ cao đứng sau thường gặp tỷ lệ thấp). Với nhóm lấy từ chính tỷ lệ của ô, trường hợp đó không xảy ra, nên trên dữ liệu thật θ quyết định nhóm (cốt lõi hay thường gặp hiện trên màn) chứ không đổi thứ tự trong chủ đề. AC1 vì vậy được hiểu là: thứ tự = `order_path`(đồ thị đã rà soát, nhóm theo θ đóng băng của snapshot, tỷ lệ), không còn cách xếp thứ hai (review 2026-12-01).

## Requirements *(mandatory)*

- **FR-001**: `build_stages` gọi `PathOrderer.order_path` (phép 8, `haido_core/domain/REGISTRY.md` dòng 8) với mọi nút là khoảng trống; chặng = chỉ số chủ đề (từ 1); cạnh = `requires` (học trước -> học sau).
- **FR-002**: Ánh xạ nhóm: `core` -> `core`; `common` -> `common`; `company_specific` -> `rare`; `None` (ẩn) -> `rare`. Tỷ lệ ẩn là 0.
- **FR-003**: Chỉ còn một cài đặt thứ tự: `order_key` được xóa. Validator `LearningPathData` và `advisor_service` cũng gọi phép 8 (`ordered_codes`).
- **FR-004**: Hình response không đổi; màn `/co-van` (#217) không đổi.

## Success Criteria

- Mọi AC có test `test_gh213_*` trong `tests/api/test_gh213_order_path.py`; cổng FR-22 vẫn xanh.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `haido_api/advisor_service.py`: lần chờ mô hình bị chặn trong hạn tổng 15 giây (`model_wait_seconds`) và ghi log `advisor_roadmap_elapsed_ms` không kèm chữ CV.

Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#108, #197)

Đợt này sửa file mà issue này từng đụng: `haido_api/schemas/learning_path.py`: `ExtractTrace` thêm `vocab_version` (mặc định `seed_version()`), `input_tokens`, `output_tokens` (mặc định `null`). Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#139 AC2)

Sửa file chung với issue này (`tools/gates/check_gates.py`, `tools/gates/deferred.json`, test của cổng): cổng FR-22 thêm probe tín hiệu và câu nhận định, mục `FR-22` rời sổ hoãn (sổ nay `{}`). Hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
