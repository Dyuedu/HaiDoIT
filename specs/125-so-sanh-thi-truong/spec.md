# Feature Specification: So tin dán với tin tương tự (số năm, số kỹ năng, lương)

**Feature Branch**: `main` (làm thẳng trên main theo yêu cầu người dùng, 2026-12-08)

**Created**: 2026-12-08

**Status**: Implemented ở API giả và web (2026-12-08). AC1, AC2, AC4, AC5 xong. AC3: phần "khi đủ mẫu thì so với khoảng giữa" làm theo đề xuất DEC-10 đã ghi trong schema của #230 (P25 đến P75, từ 30 tin có lương), #136 (DEC-10) nay đã chốt (2026-12-09) và đợt 2026-12-10 làm theo quyết định ấy: tin dán rút về một giá trị so sánh với khoảng giữa (quyết định 14, người dùng quyết 2026-12-10); phần "chưa đủ dữ liệu (X/30 tin ghi lương)" xong. Nguồn `stat` (production) vẫn trả `market.status = not_ready` vì bảng `stat_*` chưa có phân bố số năm, số kỹ năng, lương của ô (xem Clarifications). Đợt 2026-12-08 (nguồn `stat`): bảng `stat_posting_distributions` (migration 0018) do bước `aggregate` ghi; `StatMarket.posting_check` đọc thành `MarketSample` rồi gọi `build_market`, nên `market` ở production là `ready` từ snapshot đầu tiên được tổng hợp sau khi deploy. Lương của nguồn `stat` luôn "chưa đủ dữ liệu (0/30 tin ghi lương)" tới khi kho lưu lương của tin (xem Đợt 2026-12-08 nguồn stat). Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/posting_match.py`, `haido_api/stat_market.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/posting_distributions.py`, `haido_core/steps/aggregate.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi thay đổi nhưng AC không đổi: thước `salary` của `stat_posting_distributions` nay có hàng (lương đã giải ở `ingest`, #191), nên `market.salary` ở nguồn `stat` là `compared` khi ô có từ 30 cụm ghi lương, thay vì luôn "chưa đủ dữ liệu (0/30 tin ghi lương)"; dưới 30 vẫn như cũ. Các câu ở đợt 2026-12-08 nói "kho chưa lưu lương" chỉ đúng tới #191. Phân vị lương của `market.salary` nay gọi `salary_percentiles` (cùng số, cùng phép làm tròn). Test: `tests/steps/test_gh191_market_salary_end_to_end.py`, `tests/api/test_gh191_level_pay_builder.py` (so với `build_market`).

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
- (Lịch sử 2026-12-08; #136 đã chốt ngày 2026-12-09 thành DEC-10, xem đợt 2026-12-10 ở cuối.) Quy tắc dùng ở đây là đề xuất ghi trong #136 và trong docstring `PostingSalaryComparison` của #230 (trung vị và khoảng giữa P25–P75, không dùng trung bình, chỉ khi từ 30 tin có lương). Nếu #136 chốt khác thì sửa `_salary_part` trong `posting_match.py`.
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

- Đợt 2026-12-08 (#387, #388, #389): `summary.demand`/`summary.pay` (#389) đọc `market` (phân vị số năm, số kỹ năng; `salary.position`) ở máy chủ; hình `market` không đổi. Các test đổi `market` hợp lệ trong `test_fr30_fr31_posting_ready_shapes.py` bỏ `summary` trước khi kiểm.

## Đợt 2026-12-08: nguồn `stat` (#240, #241, T014)

**Vì sao**: production trả `market.status = not_ready` vì không bảng `stat_*` nào có phân bố của ô; API không được tổng hợp trên `job_*` (AD-7).

**Quyết định của đợt**

10. **Bảng** `stat_posting_distributions` (migration `0018_haido_posting_distributions`): khóa ô của `stat_cells` (khóa ngoại, như `stat_skill_rates`) + `measure` + `value`, cột `n` (số cụm). `measure` là khóa của `n_by_measure`: `experience_years`, `skill_count`, `salary` (VND một tháng). Hàng thưa (`n >= 1`). Bảng dẫn xuất của snapshot: `replace_stats` xóa rồi ghi lại cùng transaction; `publish` không chép gì (snapshot chốt thì không ghi nữa); không có bước xóa snapshot cũ.
11. **Bước tổng hợp** tính phân bố bằng hàm thuần `haido_core/domain/posting_distributions.py` (`aggregate_posting_distributions`) với cùng dân số, cùng ô (toàn quốc, số năm `any`, `all` / nhóm / cấp thô) và cùng quy tắc hợp như `skill_rates`: số năm là số nhỏ nhất đã ghi của tin khớp ô trong cụm; số kỹ năng là số mã khác nhau trong hợp kỹ năng của cụm đã quét, nên tổng phân bố số kỹ năng bằng `n_scanned` của ô (`replace_stats` từ chối nếu lệch).
12. **Lương chưa có hàng** (lịch sử của #125; từ #191 ingest đã lưu lương, xem `specs/191-luong-theo-cap/spec.md`): `job_posting_facts` không lưu lương của tin (lương chỉ có ở bảng scraper và bị bỏ ở bước ingest), nên bước tổng hợp không có gì để quy đổi. API đọc tổng 0: `salary.state = not_enough_data` và màn ghi "chưa đủ dữ liệu (0/30 tin ghi lương)" (AC3 vẫn đúng: dưới 30 tin có lương). Khi ingest lưu lương (việc mới, cần issue) thì chỉ thêm nguồn giá trị vào hàm domain; CHECK của bảng đã cho phép `salary`.
13. **API**: `StatMarket.posting_check` đọc phân bố của đúng ô và snapshot mà `match` dùng (sau khi quay về), dựng `MarketSample`, đặt `meta.cells[ô].n_by_measure` = tổng từng thước (X của "X/30") cùng `insufficient_by_measure`, rồi gọi `build_market` như bản giả. Snapshot không có hàng phân bố nào (tính trước 0018) thì `market = not_ready`; ô không có hàng ở snapshot đã tính thì tổng 0. Tổng số kỹ năng lệch `n_scanned` là dữ liệu hỏng (500).
14. **Tỷ giá**: nguồn `stat` chưa có tỷ giá của snapshot (#104 còn mở). Tin ghi lương USD thì `market = not_ready` (không đoán tỷ giá, không 500); `build_market` hiện ném `ValueError` khi thiếu tỷ giá, và hình `not_enough_data` bắt buộc có `converted`, nên không có trạng thái đúng hơn mà không sửa `posting_match.py` (ngoài phạm vi đợt này, đã báo).
15. **D1, D3 của #126** đọc số của cùng phân bố: `haido_api/posting_market_signs.py` (`market_sign_inputs`: P90, P75 số kỹ năng và P25 lương bằng phép 5 kiểu 7, dưới ngưỡng thì `null_data`; mức lương cao nhất tin ghi quy đổi bằng `convert_salary`; từ đợt 2026-12-10 thêm giá trị so sánh `posting_salary_value`) dùng chung cho nguồn giả và nguồn `stat`.

**Acceptance Scenarios (nguồn `stat`)**

1. **Given** snapshot có `stat_posting_distributions` của ô `vn.backend.junior` (30 tin ghi số năm: 10 × 0, 10 × 1, 10 × 2; 60 tin đã quét), **When** tin yêu cầu 1 năm, **Then** `years` là phân vị 50 có khoảng tin cậy, `meta.cells[...].n_by_measure = {skill_count: 60, experience_years: 30, salary: 0}`.
2. **Given** 29 tin ghi số năm, **Then** `years.state = not_enough_data` và X = 29.
3. **Given** tin ghi lương VND và ô chưa có hàng lương, **Then** `salary.state = not_enough_data` kèm lương quy đổi; có 30 hàng lương thì so với P25–P75.
4. **Given** cấp không có ô, **Then** đọc phân bố của ô mọi cấp, cùng nhãn quay về với `match`.
5. **Given** snapshot tính trước 0018, **Then** `market = not_ready`. **Given** tin ghi lương USD, **Then** `market = not_ready` (chưa có tỷ giá).
6. **Given** ô đủ tin, **Then** D1 (và D3 khi đủ tin có lương) được đánh giá ở cả hai nguồn.

Test: `tests/domain/test_gh125_posting_distributions.py`, `tests/db/test_gh125_stat_posting_distributions_table.py`, `tests/steps/test_gh125_posting_distributions_step.py`, `tests/api/test_gh125_so_sanh_thi_truong_stat.py`, `tests/api/test_gh125_market_signs.py`.

## Đợt 2026-12-10 (#191): lương ở Soi tin theo DEC-10 (#136 đã chốt)

Kiểm AC trước khi sửa: AC3 ("lương của tin hiện so với khoảng giữa khi đủ quy tắc #136; không thì chưa đủ dữ liệu (X/30 tin ghi lương)") và AC4, AC5 vẫn đúng sau đợt này; không AC nào của #125 phải đổi chữ.

Quyết định thêm (13 đến 16, nối sau 12):

13. **Trung vị**: `market.salary` thêm `median` (P50, `Stat` `percentile`, ô `cell_id`), cùng hàm `salary_percentiles` với `low` (P25), `high` (P75) và thang cấp bậc (#191). `null_data` khi `not_enough_data`; `null` khi tin không có lương số. Không có trung bình ở bất kỳ trường nào (DEC-10). Web chỉ in (AD-22).
14. **Một giá trị so sánh cho tin dán** (người dùng quyết 2026-12-10, thay cho phép so "khoảng của tin với khoảng giữa" của vòng đầu cùng ngày): tin dán được rút về MỘT giá trị bằng cùng luật mỗi tin với mẫu thị trường (`haido_core/domain/salary.py`): khoảng "A - B" là trung điểm (A + B) / 2; "Từ A" là A; "Tới X" (không cận dưới) và "0 - X" (cận dưới đúng 0) là X x `[salary].upto_factor` (0,9); theo năm chia 12 và USD nhân tỷ giá của snapshot trước (đã có ở `convert_salary`). Dùng `Decimal` và làm tròn nửa lên như `salary.py`, không `float`. Vị trí `below`/`within`/`above` là giá trị đó so với P25 và P75 của ô, biên tính là `within`. Giá trị 0 ("Tới 0", "0 - 0") là không có số: `state = not_numeric`, không phải `below`. API đưa giá trị đã so ở `market.salary.compared_vnd_month` (`Ordinal`, dương khi `compared`, `null` ở mọi trạng thái khác; schema và bộ kiểm web ép nhất quán); `converted` vẫn ghi số tin đã nêu (X, không phải 0,9X). Hệ số đọc ở cấu hình (`build_market(upto_factor=None)` lấy `load_rules().salary.upto_factor`; `StatMarket` và `FakeMarket` truyền hệ số của luật đã tiêm), không có số cứng. Hàm `posting_salary_value` ở `posting_match.py` (thay `posting_salary_band`); D3 của #126 dùng cùng hàm.
15. **Màn Soi tin**: dòng lương khi `compared` in, theo thứ tự, "so ở mức <compared_vnd_month> đ/tháng" (chỉ khi khác mức tin ghi: khoảng và "Tới X"; "Từ A" và một số duy nhất thì khỏi lặp), vị trí so với khoảng giữa, "trung vị <P50> đ/tháng", "<n> tin ghi lương" (n là `meta.cells[cell].n_by_measure.salary`; thiếu n thì bỏ mệnh đề, không in 0), tỷ giá nếu có; cận dưới 0 in là "đến X", không in "0–X". Số `compared_vnd_month` do máy chủ đưa, web không tính (AD-22). Khi `not_enough_data` vẫn "chưa đủ dữ liệu (X/30 tin ghi lương)". Dưới bảng, khi `market.status = ready`, luôn có ghi chú riêng của Soi tin (phần tử `data-pay-note`, miễn kiểm từ cấm vì có "tháng"): "Lương đăng tuyển (VND mỗi tháng) từ các nguồn có công bố, không phải lương thực nhận. Khoảng giữa chưa gồm tin ghi lương bằng USD." (không dùng chữ của thang cấp bậc vì ở đây "chưa gồm USD" nói về khoảng giữa của ô).
16. **Không xếp hạng theo lương**: không trường hay câu nào xếp tin hay vai trò theo lương.

Scenario bổ sung (kiểm ở `tests/api/test_gh191_soi_tin_pay.py`, `web/tests/gh191-soi-tin-pay.test.tsx`):

- **Given** ô có 30 tin ghi lương (8 triệu x 10, 12 triệu x 10, 20 triệu x 10), **Then** `low = 8.000.000`, `median = 12.000.000`, `high = 20.000.000`; dưới 30 thì ba mốc `null_data`.
- **Given** tin dán "Tới 21 triệu", **Then** `compared_vnd_month = 18.900.000`, vị trí `within` (khoảng giữa 8 đến 20 triệu), `converted.max_vnd_month = 21.000.000`; "Tới 8,5 triệu" là `below` (7,65 triệu); "0 - 8,5 triệu" như "Tới 8,5 triệu" (`below`) và "0 - 23 triệu" là `above` (20,7 triệu; nếu coi là khoảng thì trung điểm 11,5 sẽ là `within`).
- **Given** tin dán khoảng "5 - 9 triệu", **Then** `compared_vnd_month = 7.000.000` (trung điểm) và vị trí `below` (P25 = 8 triệu), dù khoảng giao khoảng giữa; "Từ 21 triệu" là 21 triệu, `above`.
- **Given** giá trị so sánh đúng bằng P25 hoặc P75, **Then** `within` (biên tính trong); thấp hơn P25 một đồng là `below`.
- **Given** tin dán "Tới 0", **Then** `state = not_numeric`, `compared_vnd_month = null`, không phải `below`.
- **Given** ô có 30 tin ghi lương, **Then** `compared`; 29 thì `not_enough_data` (`compared_vnd_month = null`, `converted` vẫn có).
- **Given** tin dán "Tới 40 triệu" (so ở 36 triệu), **Then** màn in "đến 40.000.000 đ/tháng" và "so ở mức 36.000.000 đ/tháng"; D3 của #126 ghi mức tin ghi 40 triệu và mức dùng để so 36 triệu thành hai dòng riêng.
- **Given** `upto_factor` khác (0,5), **Then** vị trí đổi theo hệ số: không số cứng 0,9.
