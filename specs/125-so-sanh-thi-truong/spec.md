# Feature Specification: So tin dán với tin tương tự (số năm, số kỹ năng, lương)

**Feature Branch**: `main` (làm thẳng trên main theo yêu cầu người dùng, 2026-12-08)

**Created**: 2026-12-08

**Status**: Implemented ở API giả và web (2026-12-08). AC1, AC2, AC4, AC5 xong. AC3: phần "khi đủ mẫu thì so với khoảng giữa" làm theo đề xuất DEC-10 đã ghi trong schema của #230 (P25 đến P75, từ 30 tin có lương), nhưng #136 vẫn mở; phần "chưa đủ dữ liệu (X/30 tin ghi lương)" xong. Nguồn `stat` (production) vẫn trả `market.status = not_ready` vì bảng `stat_*` chưa có phân bố số năm, số kỹ năng, lương của ô (xem Clarifications).

**Input**: GitHub issue [#125](https://github.com/Dyuedu/HaiDoIT/issues/125) (story US-D2) và các task [#240](https://github.com/Dyuedu/HaiDoIT/issues/240) (số năm và số kỹ năng), [#241](https://github.com/Dyuedu/HaiDoIT/issues/241) (lương theo quy tắc lương), [#242](https://github.com/Dyuedu/HaiDoIT/issues/242) (câu "không phải kết luận"), [#243](https://github.com/Dyuedu/HaiDoIT/issues/243) (kiểm thử).

## Bối cảnh

Người mới dán một tin tuyển dụng và muốn biết yêu cầu của tin có "quá tay" cho cấp bậc đó không. Hình `ready` của mục `market` trong `GET /api/v1/posting-check` đã chốt ở #230 (`PostingMarket`, `PostingPercentile`, `PostingSalaryComparison`, `check_against_meta`) nhưng chưa nguồn nào điền. Issue này điền số và dựng mục trên màn.

## Quyết định

1. **Ô so sánh** là ô mà mục `match` đã dùng (`data.cell_id`, sau khi quay về như `skill-rates`). Cấp có ô riêng thì là ô "vai trò và cấp"; cấp không có ô (hay `unknown`) quay về ô mọi cấp của vai trò, nhãn quay về ở `meta.cells[cell_id].fallback_label` (màn đã in nhãn này). Không thêm ô mới vào `meta`.
2. **Phân vị là hạng giữa** (phép 5, `haido_core/domain/percentiles.py`): `100 × (số tin nhỏ hơn + nửa số tin bằng) / n`, làm tròn nửa lên thành số nguyên ở máy chủ. Số kỹ năng của tin là số mã kỹ năng khác nhau đã nhận diện.
3. **Ngưỡng** do `suppression_for(MeasureKind.PERCENTILE, n, min_sample)` quyết (n là `n_by_measure` của thước đó trong ô); không chỗ nào khác so với 30.
4. **Khoảng tin cậy 95%** (AD-26) chỉ khi `min_sample <= n < ci_below_n` (30 đến 99): bootstrap 1000 lần, seed là `<ngày snapshot>|<ô>|<thước đo>` (#105), băm SHA-256 thành hạt của một `random.Random` riêng. Cận dưới làm tròn xuống, cận trên làm tròn lên, rồi kẹp để bao điểm.
5. **Lương** (#241): lương của tin quy về VND một tháng (USD nhân tỷ giá của snapshot, theo năm chia 12). Từ 30 tin có lương thì so với P25 đến P75 của ô (phép 5, kiểu 7) và ghi `below` / `within` / `above`; dưới 30 thì `not_enough_data` và màn ghi "chưa đủ dữ liệu (X/30 tin ghi lương)", X là `n_by_measure.salary`. Tin không ghi lương: `not_stated` + `salary_not_stated` (trung tính). Tin nói về lương mà không có số: `not_numeric`.
6. **Nguồn chỉ đưa phân bố** (giá trị → số tin) qua `MarketSample`; `build_market` (`haido_api/posting_match.py`) dùng chung cho mọi nguồn. Tổng mỗi phân bố phải bằng `n_by_measure` của ô, lệch là `ValueError` (lỗi của nguồn).
7. **Bản giả**: `haido_api/fixtures/fake_posting_market.json` có ba hình (trọng số theo giá trị) và tỷ giá giả; `FakeMarket` rải `n_by_measure` của ô lên hình bằng phần dư lớn nhất. Ô `vn.backend.junior`: số năm 24/30, số kỹ năng 32 (có khoảng tin cậy), lương 9/30. Ô `vn.backend`: 110 / 157 / 35, đủ mẫu cả ba, không có khoảng tin cậy.
8. **Nguồn `stat`** giữ `not_ready`: `stat_*` chưa có phân bố của ô, và API không được tổng hợp từ `job_*` (AD-7). Khi bước tổng hợp ghi một bảng phân bố (giá trị, số tin) theo ô và thước, `StatMarket.posting_check` chỉ cần đọc bảng đó thành `MarketSample` rồi gọi `build_market` như bản giả.
9. **Web**: `web/lib/market-comparison-view.ts` (hàm thuần) và `web/app/components/soi-tin/market-comparison.tsx`. Mọi số, trạng thái, X và 30 lấy từ response (AD-22). Chữ số chỉ ở ô bảng; câu giải thích và câu "không phải kết luận" không có chữ số (DEC-6).

## Clarifications

- Câu cố định của #242: "Đây là so sánh để bạn tự kiểm, không phải kết luận về tin." Hiện khi và chỉ khi `market.status = ready`.
- #136 (DEC-10) còn mở. Quy tắc dùng ở đây là đề xuất ghi trong #136 và trong docstring `PostingSalaryComparison` của #230 (trung vị và khoảng giữa P25–P75, không dùng trung bình, chỉ khi từ 30 tin có lương). Nếu #136 chốt khác thì sửa `_salary_part` trong `posting_match.py`.
- #104 (quy đổi lương theo tỷ giá của snapshot) còn mở: tỷ giá ở đây là tham số của nguồn (`fx`); bản giả dùng tỷ giá giả `fx-fake-2026-11-03`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Số năm và số kỹ năng thành phân vị (Priority: P1)

**Why this priority**: AC1, AC2 của #125; #240.

**Independent Test**: `tests/api/test_fr30_gh125_so_sanh_thi_truong.py::test_fr30_gh125_ac1_*`, `::test_ad26_gh125_ac1_*`, `::test_fr30_gh125_ac2_*`; `tests/domain/test_ad26_gh105_phan_vi.py`; web `web/tests/gh125-market-comparison.test.tsx` (AC1, AC2).

**Acceptance Scenarios**:

1. **Given** ô có 30 tin ghi số năm (10 tin 0 năm, 10 tin 1 năm, 10 tin 2 năm), **When** tin dán yêu cầu 1 năm, **Then** `years.state = compared`, phân vị 50, có khoảng tin cậy bao điểm.
2. **Given** ô có từ 100 tin, **Then** có phân vị và không có khoảng tin cậy.
3. **Given** ô có 29 tin, **Then** `not_enough_data`, phân vị `null_data`; màn ghi "chưa đủ dữ liệu (29/30)" với X lấy từ `meta`.
4. **Given** tin không ghi số năm, **Then** `years.state = not_stated`; màn ghi "Tin không ghi số năm kinh nghiệm".

### User Story 2 - Lương so với khoảng giữa (Priority: P2)

**Why this priority**: AC3, AC4 của #125; #241.

**Independent Test**: `::test_fr30_dec10_gh125_ac3_*`, `::test_fr30_gh125_ac3_*`, `::test_ad10_gh125_*`, `::test_fr31_gh125_ac4_*`; web AC3, AC4.

**Acceptance Scenarios**:

1. **Given** từ 30 tin có lương trong ô, **When** tin ghi lương dạng số, **Then** `salary.state = compared` với P25, P75 và vị trí `below` / `within` / `above`.
2. **Given** dưới 30 tin có lương, **Then** `not_enough_data` kèm lương đã quy đổi; màn ghi "chưa đủ dữ liệu (X/30 tin ghi lương)".
3. **Given** tin không ghi lương, **Then** `not_stated` + `salary_not_stated`; màn ghi "Tin này không ghi lương", dòng `data-tone="neutral"`, không có `role="alert"`.

### User Story 3 - Câu "không phải kết luận" (Priority: P1)

**Why this priority**: AC5 của #125; #242.

**Independent Test**: `::test_fr30_gh125_ac5_*`; web AC5.

**Acceptance Scenarios**:

1. **Given** `market.status = ready`, **Then** `note = comparisons_not_verdict` và màn hiện câu cố định.
2. **Given** `market.status = not_ready` (nguồn `stat`), **Then** màn không có bảng, không có câu đó, chỉ câu "đang hoàn thiện".

## Requirements

- **FR-30**: phân vị số năm và số kỹ năng; lương so với khoảng giữa; "chưa đủ dữ liệu (X/30)".
- **AD-22**: máy chủ tính mọi số; web chỉ in.
- **AD-26**: khoảng tin cậy 95% khi 30 <= n < 100, tất định theo seed (#105).
- **DEC-6**: câu không có chữ số ngoài ô dữ liệu. **FR-25/31/47**: không có từ cấm.

- Đợt 2026-12-08 (#124 AC4): ghép vào màn Soi tin; `warnings` của `posting-check` dựng bằng `posting_warnings.build_warnings` ở cả nguồn giả và `stat`; mục chờ "đang hoàn thiện" bỏ khỏi `posting-view.ts`. Xem `specs/124-soi-tin-chi-xem-so-sanh/`.
