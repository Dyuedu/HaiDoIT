# Feature Specification: Dấu hiệu cần kiểm của tin dán (#126; #244, #245, #246, #247)

**Feature Branch**: `main` (làm thẳng trên main theo yêu cầu của người dùng, 2026-12-08)

**Created**: 2026-12-08

**Status**: Implemented trong phạm vi file sở hữu; chờ nối vào `posting_check` (`fake_market.py`, `stat_market.py`) và vào màn (`soi-tin-screen.tsx`) — hai việc nối do người khác làm (xem plan.md). Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/posting_match.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi thay đổi nhưng quy tắc và AC không đổi: số P25 lương của ô cho D3 nay có khi ô có từ 30 cụm ghi lương (lương đã giải ở `ingest`, #191), nên D3 ở nguồn `stat` có thể đánh giá được thay vì luôn `not_enough_data` vì thiếu lương. Test: `tests/steps/test_gh191_market_salary_end_to_end.py`. Đợt 2026-12-10 (#191): D3 bắn theo một giá trị so sánh của lương tin, dữ kiện D3 thêm `compared_vnd_month` (xem mục cuối); AC không đổi.

**Input**: GitHub issue [#126](https://github.com/Dyuedu/HaiDoIT/issues/126) — [US-D3] Spot warning signs before I send my details. Task: #244 (danh sách chi tiết thường có), #245 (phí hoặc kênh chat cá nhân), #246 (khớp tin đã thu thập), #247 (test, gồm dán hai lần cùng kết quả). Yêu cầu gốc: FR-31, FR-32 (tag `archive/bmad`), AD-10, AD-11, AD-22, DEC-6.

## Bối cảnh

Hình `warnings` của `GET /api/v1/posting-check` đã chốt ở #230 (`specs/230-hinh-soi-tin/`): `checklist` bốn mục, `signs` bảy dấu hiệu D1–D7, `collected_match`, `salary_note`, `disclaimer`. Tới nay cả hai nguồn trả `not_ready`. Lát này:

- **Máy chủ** (AD-22): mô-đun thuần `haido_api/posting_warnings.py` dựng `PostingWarnings` `ready` từ `PostingFacts` (mã và số của bước một), `level` đã chọn, mục `match` đã dựng và (tùy chọn) số của ô cho D1, D3. Mọi so sánh (chức danh với cấp bậc, ngưỡng D2, D4, kênh chỉ cá nhân) nằm ở đây.
- **Web**: `web/lib/posting-signals.ts` (hàm thuần, chỉ đặt câu) và `web/app/components/soi-tin/warning-checklist.tsx` (chỉ vẽ). Trích dẫn nguyên văn (`contact_quotes`, `fee_mentions`) và site, ngày thấy đầu, link của tin khớp lấy từ response bước một; không bao giờ đi lên bước hai (AD-11, #230).

## User Scenarios & Testing

### User Story 1 - Kiểm chi tiết thường có và dấu hiệu trước khi gửi thông tin (Priority: P1)

Người tìm việc mới vào nghề dán một tin, thấy bốn chi tiết thường có (có hay không), các dấu hiệu cần tự kiểm (kèm điều đã tìm thấy) và tin này đã từng xuất hiện trong dữ liệu chưa.

**Acceptance Scenarios** (mỗi AC của #126 một scenario):

1. **AC1 (#244)** — **Given** một tin đã đọc, **When** bước hai trả `warnings`, **Then** `checklist` có đủ bốn mục `company_named`, `salary_stated`, `duties_described`, `title_matches_level`, mỗi mục `present` là có (`true`) hoặc không (`false`); `title_matches_level` là `null` (chưa so được) khi chức danh không nêu cấp hoặc cấp là `unknown`/`all`. Màn hiện mỗi mục là "Có", "Không có" hoặc "Chưa rõ".
2. **AC2 (#245)** — **Given** tin nhắc phí hoặc đặt cọc, hoặc tin chỉ có kênh liên hệ Zalo, Telegram hoặc email cá nhân, **When** màn hiện dấu hiệu, **Then** D6 hoặc D5 `triggered` và màn trích nguyên văn điều đã tìm thấy (`fee_mentions[0:quote_count]`, `contact_quotes` của các kênh trong `fact.channels`). Có thêm một kênh công ty thì D5 không kích hoạt.
3. **AC3 (#246)** — **Given** bước một có `collected`, **When** màn hiện, **Then** có trang đăng, ngày thấy lần đầu, số lần đăng lại (và số snapshot, link tin gốc); D4 kích hoạt khi đăng lại ≥ 2 lần hoặc xuất hiện qua ≥ 30 snapshot.
4. **AC4 (#246)** — **Given** không có tin khớp, **Then** màn ghi đúng câu "Chưa thấy tin này trong dữ liệu đã thu thập — điều này không nói gì về tin." và D4 là `not_evaluable` (`not_in_data`), không phải dấu hiệu.
5. **AC5 (#244, #245)** — **Given** bất kỳ mục nào, **Then** mỗi mục nêu một sự kiện kèm "Tự kiểm lại."; không câu nào chứa "lừa đảo", "tin giả", "tin ma" (test quét cả câu chữ của web lẫn JSON của máy chủ, và chứng minh bộ quét bắt được cụm cấm).
6. **AC6 (#247)** — **Given** cùng một tin dán hai lần, **Then** `warnings` (JSON) và bản nhìn của màn giống hệt nhau.

### Edge Cases

- Thiếu `company_named` hoặc `duties_described` trong query (client cũ): `warnings` vẫn `not_ready`, không đoán.
- D1, D3 không có số của ô (mục `market` #125 chưa nối): `not_evaluable` `not_enough_data`; tin không có lương số thì D3 `no_numeric_salary`.
- D2 khi ô không đủ mẫu để chia nhóm (`group = null`): `not_evaluable`.
- Đường đọc bằng model (`ModelPostingReader`) hiện luôn trả `collected = null` (#232): ở production AC3 chưa bao giờ hiện, AC4 luôn hiện. Tra tin đã thu thập bằng cụm (#100) và vòng đời (#90) chưa làm ở lát này (xem "Còn lại").

## Requirements

- **FR-001**: `build_warnings` là hàm thuần, tất định; không đọc cơ sở dữ liệu, không nhận chữ của tin.
- **FR-002**: Ngưỡng D2 (≥ 4 kỹ năng, > 50% riêng) và D4 (≥ 2 lần đăng lại hoặc ≥ 30 snapshot) nằm trong `SignThresholds` (một chỗ, có mặc định theo FR-31). AD-10 muốn chúng ở `config/rules.toml`: chuyển khi nối (file này không thuộc lát).
- **FR-003**: Web không tính, không so: chỉ đặt câu theo mã và in số trong ô dữ liệu (DEC-6: câu không có chữ số).
- **FR-004**: `salary_note = salary_not_stated` khi tin không có lương số; câu trung tính của FR-31, không phải dấu hiệu.

## Success Criteria

- Mỗi AC có ít nhất một test tên chứa mã FR/AD (`test_fr31_gh126_*`, `fr31-gh126-*.test.tsx`).

## Còn lại

- Nối `build_warnings` vào `posting_check` của hai nguồn và `WarningChecklist` vào màn (người khác).
- Tra tin đã thu thập cho đường model (FR-32, #246 phần "Operation 7"): cần truy vấn cụm/vòng đời từ chữ dán mà không lưu chữ (AD-11).
- Chuyển `SignThresholds` vào `config/rules.toml` (AD-10).

- Đợt 2026-12-08 (#124 AC4): ghép vào màn Soi tin; `warnings` của `posting-check` dựng bằng `posting_warnings.build_warnings` ở cả nguồn giả và `stat`; mục chờ "đang hoàn thiện" bỏ khỏi `posting-view.ts`. Xem `specs/124-soi-tin-chi-xem-so-sanh/`.

- Đợt 2026-12-08 (#387, #388, #389): #388 đổi cách trình bày: dấu hiệu kích hoạt đứng đầu, chi tiết có gộp một dòng mở được, dấu hiệu không kích hoạt / chưa đánh giá được gộp một dòng; `WarningView.unrated` thay bằng `others`, thêm `missing`, `present`. AC1 (mỗi mục vẫn đánh dấu Có / Không có / Chưa rõ) và AC5 vẫn đúng; test web sửa theo hình mới.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). D1, D3 nay nhận số của ô (P90, P75 số kỹ năng, P25 lương qua `haido_api/posting_market_signs.py`) ở cả hai nguồn, đúng như quy tắc "thiếu số của ô thì `not_enough_data`" (quy tắc không đổi; chỉ là số của ô đã có). Ở nguồn `stat`, D3 vẫn `not_enough_data` khi ô chưa có 30 tin có lương (kho chưa lưu lương). Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191, vòng sửa review cùng ngày; người dùng quyết một giá trị so sánh cho tin dán): D3 bắn theo MỘT giá trị so sánh của lương tin, cùng hàm `posting_salary_value` với `market.salary` (#125, quyết định 14): khoảng "A - B" là trung điểm, "Từ A" là A, "Tới X" và "0 - X" là X x `[salary].upto_factor` (0,9), đã quy VND một tháng; D3 bắn khi `skill_count >= P75` và giá trị so sánh `<= P25` của ô. Hợp đồng của dữ kiện D3: `salary_ceiling_vnd_month` VẪN là mức cao nhất tin ghi (cận trên; chỉ nêu cận dưới thì cận dưới), để hiện, KHÔNG để so; thêm `compared_vnd_month` là giá trị đã so (`Ordinal`, bắt buộc). Web hiện hai dòng riêng: "Lương cao nhất tin ghi" (mức tin ghi, ví dụ 40 triệu) và "Mức lương dùng để so" (ví dụ 36 triệu); dòng "Lương trần của tin" bỏ vì 36 triệu không được gọi là lương trần của tin ghi 40 triệu. Lương 0 ("Tới 0", min và max đều 0 hoặc null) là `not_evaluable` `no_numeric_salary`, không phải bắn. Thiếu giá trị so sánh (USD không tỷ giá) thì `not_enough_data`. Kiểm AC trước khi sửa: không AC nào của #126 nói về D3, lương trần hay giá trị so ("The checklist marks ... salary stated" chỉ đọc có hay không có lương), nên các AC không đổi và không phải dừng. Test: `tests/api/test_gh191_soi_tin_pay.py` (D3), `tests/api/test_fr31_gh126_posting_warnings.py`, `tests/api/test_gh125_market_signs.py`, `web/tests/gh191-soi-tin-pay.test.tsx` (nhãn D3).
