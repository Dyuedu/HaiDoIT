# Feature Specification: Lương đăng tuyển theo cấp trên bậc thang (#191)

**Feature Branch**: `gh-191-luong-theo-cap`

**Created**: 2026-12-09

**Status**: Implemented (2026-12-09): bộ giải lương, cột lương ở kho, thước `salary` của `stat_posting_distributions`, `levels[].pay` của API (giả và thật) và màn web (cột lương, ghi chú dưới bảng). Đợt sửa theo review cùng ngày ghi ở `tdd.md`. AC4 của #118 xong cả backend và web. Đợt 2026-12-10: Soi tin (#125, #126) theo cùng DEC-10 (trung vị, ghi chú riêng "khoảng giữa chưa gồm tin USD", n tin ghi lương); tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (người dùng quyết 2026-12-10, `market.salary.compared_vnd_month`), D3 bắn theo giá trị ấy; xem Scenario 8 và `tdd.md`.

**Input**: GitHub issue [#191](https://github.com/Dyuedu/HaiDoIT/issues/191) (task của story #118 US-A9), quyết định DEC-10 ở [#136](https://github.com/Dyuedu/HaiDoIT/issues/136) (ghi ngày 2026-12-09), AC4 của [#118](https://github.com/Dyuedu/HaiDoIT/issues/118): "A level shows its posted-salary range when the rule on #136 is met, and otherwise says 'not enough data'."

## Bối cảnh

Sau DEC-10, một nhóm tin chỉ được hiện lương đăng tuyển khi có ít nhất 30 tin (cụm) của nhóm ghi lương dạng số; hiện trung vị và khoảng giữa P25–P75, không bao giờ là trung bình; luôn ghi số tin ghi lương và rằng đây là lương đăng tuyển từ nguồn có công bố, không phải lương thực nhận; không xếp vai trò theo lương. Trước #191 kho không lưu lương của tin (chữ lương chỉ có ở bảng scraper và bị bỏ ở `ingest`), nên thước `salary` của `stat_posting_distributions` (migration 0018) luôn rỗng. #191 làm đường từ chữ lương đến con số trên bậc thang, và đồng thời làm `market.salary` của #125 và dấu hiệu D3 của #126 có dữ liệu.

## Quyết định (planner chốt, 2026-12-09)

1. **Một giá trị cho mỗi tin, VND một tháng gross** (`haido_core/domain/salary.py`, hàm thuần `parse_salary(text, cfg)`): khoảng "A - B" lấy trung điểm; "Từ A", "From A", "A-" (CareerLink "5000000- VND") lấy A; "Tới B", "Up to B" lấy B x `upto_factor` (0,9); "/năm" chia 12; một số không có từ khóa là chính số đó. Làm tròn nửa lên về đồng.
2. **USD không có giá trị** trong lần này: tỷ giá của snapshot chưa có (#104). Khoảng 200 trong khoảng 3.400 tin ghi lương dạng số trên prod 2026-12-08 là USD. Đơn vị "tr", "triệu", "VND", "₫" thắng dấu "$" lạc ("$ 40tr-50tr /tháng" là VND).
3. **Không ghi lương**: "Thỏa thuận", "Thoả thuận", "Thương lượng", "Cạnh tranh", "Negotiable", "Competitive", "Sign in to view salary", chuỗi rỗng. Giá trị sau quy đổi ngoài `[min_vnd_month, max_vnd_month]` (1 đến 500 triệu một tháng) coi như không ghi lương ("18-30 ₫/tháng"). Chuỗi không đọc được là `None`, không ném lỗi.
4. **Cấu hình (AD-10)**: bảng `[salary]` của `config/rules.toml` có `parser_version`, `upto_factor`, `min_vnd_month`, `max_vnd_month`; ngưỡng 30 là `min_sample` (dùng lại, không khóa riêng). `config_version` tăng thành `2026-12-09.1`.
5. **Kho (AD-4, AD-11)**: `job_posting_facts.salary_vnd_month` (INTEGER, NULL được) và `salary_version` (TEXT, NULL được), migration `0019_haido_fact_salary`. Chữ lương không được lưu. `ingest` giải lương lúc chữ còn trong bộ nhớ (cùng chỗ với nhãn của #283); `FactVersion` thêm hai trường nên đổi lương ở nguồn thì thêm phiên bản mới (AD-4, chỉ thêm).
6. **Tin cũ có giá trị sau MỘT lượt ingest** (không cần chạy backfill riêng; tin mà hàng `jobs` của scraper đã mất thì giữ `salary_vnd_month` NULL và tính là không ghi lương, vì không còn chữ để giải): `stale_in_window` coi `salary_version` NULL hoặc khác bản hiện hành là cũ (như `vocab_version` của #101), nên lượt `ingest` kế tiếp đọc lại `jobs` qua `read_facts` và thêm phiên bản tại S cho mọi tin còn trong cửa sổ 60 ngày, kể cả tin không quan sát hôm đó. Đổi luật giải thì đổi `parser_version` để cùng đường này giải lại.
7. **Phân bố của ô (`posting_distributions`)**: thước `salary` mỗi cụm một giá trị là trung vị (số chẵn lấy giá trị nhỏ của hai giá trị giữa, để tất định) của lương GỘP từ mọi tin thành viên của cụm nằm trong cửa sổ (`population` dựng một `CountedPosting` cho mỗi cụm; cấp và ô của cụm lấy từ tin đại diện); cụm không tin nào có lương thì bỏ. Tổng phân bố là số cụm ghi lương, X của "X/30". `aggregate` không đổi cách đếm `n` của ô.
8. **API**: `LevelLadderData.levels[].pay = {status: ok | not_enough_data, n_stated, p25, p50, p75}`; ba mốc là `Stat` `kind = percentile` VND một tháng, ô của cấp. `ok` khi `n_stated >= min_sample`. `n_stated` hiện ở cả hai trạng thái; `not_enough_data` thì ba mốc `null_data`, không có số thay thế. Phân vị tính bằng phép 5 (`salary_percentiles` của `posting_match.py`, MỘT hàm dùng chung với `market.salary` của #125, nên hai màn ra cùng số). Đọc từ `stat_posting_distributions` (thước `salary`, ô cấp, nhánh `all`, mọi số năm, toàn quốc) cùng snapshot với tỷ lệ kỹ năng; không tổng hợp trong SQL (AD-7). `meta.cells[cấp].n_by_measure.salary = n_stated`.
9. **Không xếp hạng**: thứ tự cấp luôn là thang; không trường nào xếp vai trò hay cấp theo lương.
10. **Bản giả**: `fake_market.json`, mục `level_ladder[vai trò][cấp].salary_vnd_month` là phân bố `{lương: số cụm}`; backend có Junior 30 (ok, đúng ngưỡng), Mid 52 (ok), Senior 29 (chưa đủ, sát ngưỡng), Intern 4, Fresher 3, Lead 0; `data_engineer` không có lương.
11. **Web** (đã làm trong thay đổi này, `web/lib/level-ladder*.ts`, `level-ladder-screen.tsx`): ô lương ở mỗi dòng cấp và một ghi chú dưới bảng. Web chỉ đổi đơn vị VND sang triệu để in, không tính thống kê (AD-22). Ghi chú: "Lương đăng tuyển (VND mỗi tháng) từ các nguồn có công bố, không phải lương thực nhận. Chưa gồm tin ghi lương bằng USD." (phần tử `data-pay-note` được miễn kiểm từ cấm AC5 vì có chữ "tháng" của đơn vị, như `data-skill-name` của tên kỹ năng).
12. **Snapshot chưa có hàng phân bố nào** (tính trước migration 0018): `GET /level-ladder` trả 404 `unknown_cell` kèm `snapshot_date`, theo mẫu của `skill_pairs` trước 0017 (`_has_distributions` như `posting_check`). Chọn 404 thay vì thêm trạng thái `not_ready` cho `pay` để không đổi hợp đồng (`status` vẫn chỉ `ok | not_enough_data`) và không in "0/30" sai sự thật. Snapshot có hàng phân bố ở bất kỳ ô nào mà cấp không có hàng lương thì vẫn là 0/30 thật.
13. **Cận dưới đúng 0** ("0.0 - 45 triệu", thật trên prod) là "Tới B" (B x `upto_factor`); "0.1 - 3 triệu" vẫn là trung điểm. `parser_version` giữ `salary-1` vì chưa phát hành.

## Giới hạn đã biết

- USD không có giá trị cho tới #104: lệch DEC-10 ("USD quy đổi theo tỷ giá của snapshot"); ghi chú trên màn nói rõ "Chưa gồm tin ghi lương bằng USD".
- Chuỗi tự do có hai số rời nhau có thể bị đọc thành một khoảng; chưa thấy trên prod.
- Không có chặn ở tầng tổng hợp theo `salary_version` cho snapshot cũ: snapshot đã công bố giữ số của bộ giải lúc tính.
- `parser_version` nâng bằng tay: đổi bất kỳ ca nào của bảng ca `test_gh191_salary_parser.py` hoặc luật ở `salary.py` thì phải nâng `[salary].parser_version` (test ghim `salary-1` nhắc việc này).

## User Scenarios & Testing *(mandatory)*

### Scenario 1 - Cấp đủ 30 tin ghi lương hiện khoảng lương (Priority: P1)

AC của #191 và AC4 của #118 (vế đủ quy tắc DEC-10).

1. **Given** cấp Junior của backend có 30 cụm ghi lương (10 triệu x 6, 12 triệu x 8, 15 triệu x 8, 18 triệu x 5, 20 triệu x 3), **When** gọi `GET /api/v1/level-ladder?role=backend`, **Then** `pay.status = ok`, `n_stated = 30`, `p25 = 12.000.000`, `p50 = 15.000.000`, `p75 = 17.250.000` (kind `percentile`, `shown`, ô `vn.backend.junior`).
2. **Given** cùng phân bố, **Then** ba mốc bằng chính xác con số mà `market.salary.low` và `market.salary.high` của #125 cho cùng phân bố (cùng hàm).
3. **Given** làm tròn: P50 là 10.000.000,5 thì ra 10.000.001 (nửa lên).

### Scenario 2 - Cấp dưới 30 tin nói "chưa đủ dữ liệu" kèm X/30 (Priority: P1)

AC của #191 và AC4 của #118 (vế còn lại), quy tắc DEC-10 "dưới 30 thì X/30, không số thay thế".

1. **Given** Senior có 29 cụm ghi lương, **Then** `pay.status = not_enough_data`, `n_stated = 29`, `p25`, `p50`, `p75` đều `null_data` với `value = null`.
2. **Given** đúng 30, **Then** `ok` (29 chưa đủ, 30 đủ).
3. **Given** cấp không có tin (Lead) hoặc vai trò không có lương (`data_engineer`), **Then** vẫn có `pay`, `not_enough_data`, `n_stated = 0`; snapshot đã có hàng phân bố (ở bất kỳ ô nào) mà cấp không có hàng lương thì 0/30 thật. Snapshot chưa có hàng phân bố nào là 404 `unknown_cell` (quyết định 12).
4. **Given** `n_stated` lớn hơn số tin của cấp, **Then** lỗi máy chủ (dữ liệu hỏng), không chọn ngầm một số.

### Scenario 3 - Mỗi tin một giá trị đúng theo DEC-10 (Priority: P1)

Quy tắc DEC-10 "một giá trị cho mỗi tin" (`test_ad10_gh191_*`).

1. "12 - 18 triệu" 15 triệu; "7000000-9000000 VND" 8 triệu; "15tr-50tr ₫/tháng" 32,5 triệu; "$ 40tr-50tr /tháng" 45 triệu (VND vì có "tr").
2. "Từ 5 triệu" 5 triệu; "5000000- VND" 5 triệu; "Tới 75 triệu" 67,5 triệu; "Tới 50tr ₫/tháng" 45 triệu.
3. "300tr-400tr ₫/năm" 29.166.667 (350 triệu chia 12); "Tới 450tr ₫/năm" 33,75 triệu.
4. USD ("$ 500-2,000 /tháng", "1,300 - 1,500 USD", "Tới $ 1,500 /tháng") không có giá trị; "Thỏa thuận", "Thương lượng", "Cạnh tranh", "Negotiable", "Sign in to view salary", rỗng không có giá trị; "18-30 ₫/tháng" ngoài cận không có giá trị.
5. Hệ số 0,9 và cận đọc từ config (đổi `upto_factor` hay `max_vnd_month` thì kết quả đổi).
6. "0.0 - 45 triệu" 40,5 triệu (cận dưới 0 là "Tới B"); "0.1 - 3 triệu" 1,55 triệu (trung điểm); `parser_version` ghim `salary-1`.

### Scenario 4 - Tin cũ có giá trị sau một lượt ingest (Priority: P1)

Bảo đảm "sau một lượt ingest ban đêm, mọi tin trong cửa sổ có giá trị" (không chỉ tin mới thấy).

1. **Given** dữ kiện cũ (trước 0019: `salary_version` NULL), tin u1 không còn quan sát hôm nay nhưng còn trong cửa sổ, **When** chạy `ingest` một lần, **Then** u1 có phiên bản mới tại ngày đó với lương đã giải; chạy lại không thêm gì.
2. **Given** đổi `parser_version`, **Then** lượt kế tiếp giải lại cả tin không quan sát hôm đó.
3. **Given** tin đã mất khỏi bảng `jobs` của scraper, **Then** giữ nguyên, không lỗi.
4. **Given** kho sau `ingest`, **Then** không cột nào chứa chữ lương (AD-11): chỉ `salary_vnd_month` và `salary_version`.

### Scenario 5 - Phân bố lương của ô và các nơi dùng lại (Priority: P1)

1. **Given** cụm có tin thành viên lương (10, 20, 30, 40 triệu), **Then** giá trị của cụm là 20 triệu (trung vị dưới); (10, 20) cho 10.
2. **Given** cụm có thành viên ở hai cấp khác nhau, **Then** cụm thuộc ô của tin đại diện và góp trung vị lương của MỌI thành viên còn trong cửa sổ; ô nhóm (entry, mọi cấp) gộp theo cấp của cụm.
3. **Given** cụm không có lương, **Then** bị bỏ khỏi phân bố lương nhưng vẫn nằm trong `n` của ô.
4. **Given** ô có 30 cụm ghi lương, **Then** `market.salary.state = compared` ở #125 (trước #191 luôn `not_enough_data`) và D3 của #126 có số P25 lương `shown`; dưới 30 thì không đổi so với trước.

### Scenario 6 - Ràng buộc kiến trúc (Priority: P2)

1. AD-7: đường đọc lương của API (`_ladder_salary`) chỉ đọc `stat_posting_distributions`, không nhắc bảng tin, không `SUM/AVG/GROUP BY/percentile_cont`; phân vị tính ở Python.
2. AD-17: `Envelope` bắt `pay.n_stated` lệch `meta.cells[...].n_by_measure.salary`, `status` lệch ngưỡng; `display` của ba mốc khớp `status`.
3. Bản giả và bản thật cùng `data` và `n_by_measure` khi gieo cùng số.
4. Không trường nào xếp cấp hay vai trò theo lương; `pay` không có trung bình, khoảng tin cậy.

### Scenario 7 - Màn web in lương từng cấp (Priority: P1)

AC4 của #118, phần màn hình (`web/tests/gh191-level-ladder-pay.test.tsx`).

1. **Given** cấp `ok`, **Then** ô lương in "Lương đăng tuyển: 12–17,25 triệu, trung vị 15 triệu (30/32 tin ghi lương)": số là số của API qua phép chia 10^6, `n_stated/count` của API.
2. **Given** cấp chưa đủ, **Then** ô in "Lương: chưa đủ dữ liệu (n/30 tin ghi lương)", 30 là `meta.thresholds.min_sample`, không có số tiền.
3. **Given** ghi chú dưới bảng, **Then** nói lương đăng tuyển không phải lương thực nhận, đơn vị VND mỗi tháng và chưa gồm tin USD.
4. **Given** P25 bằng P75 (hoặc hai đầu cùng làm tròn, ví dụ 29,17), **Then** in một giá trị ("20 triệu"), không in "20–20 triệu".
5. **Given** trang có chữ lương, **Then** vẫn qua kiểm từ cấm AC5 của #118; thứ tự cấp vẫn là thang; envelope có `pay` sai hợp đồng thì "không đọc được số liệu".

### Scenario 8 - Soi tin theo cùng DEC-10 (Priority: P1, đợt 2026-12-10)

Mở rộng sang so sánh lương của #125 (và trần lương của D3 ở #126); chi tiết quyết định ở `specs/125-so-sanh-thi-truong/spec.md` (13 đến 16). Test: `tests/api/test_gh191_soi_tin_pay.py`, `web/tests/gh191-soi-tin-pay.test.tsx`.

1. **Given** ô có từ 30 tin ghi lương, **Then** `market.salary` có `low` (P25), `median` (P50), `high` (P75) cùng hàm `salary_percentiles` với thang cấp bậc; dưới 30 thì ba mốc `null_data`; không trường nào là trung bình.
2. **Given** tin dán, **Then** lương được rút về MỘT giá trị so sánh theo cùng luật mỗi tin với mẫu thị trường (`salary.py`): "A - B" là trung điểm, "Từ A" là A, "Tới X" và "0 - X" là X x `upto_factor` (đọc ở cấu hình), Decimal nửa lên; vị trí là giá trị ấy so với P25 đến P75, biên tính trong; `market.salary.compared_vnd_month` đưa giá trị, `converted` vẫn ghi số tin đã nêu. Lương 0 là `not_numeric`. D3 (#126) bắn theo cùng giá trị; `salary_ceiling_vnd_month` vẫn là mức tin ghi, `compared_vnd_month` là mức đã so.
3. **Given** màn Soi tin có so sánh, **Then** dòng lương khi đủ mẫu in "trung vị <P50> đ/tháng" và "<n> tin ghi lương"; khi chưa đủ in "chưa đủ dữ liệu (X/30 tin ghi lương)"; khi giá trị so sánh khác mức tin ghi thì in "so ở mức <số> đ/tháng"; thiếu n thì bỏ mệnh đề; cận dưới 0 in "đến X". Dưới bảng luôn có ghi chú riêng của Soi tin "Lương đăng tuyển (VND mỗi tháng) từ các nguồn có công bố, không phải lương thực nhận. Khoảng giữa chưa gồm tin ghi lương bằng USD." (`data-pay-note`).
4. **Given** màn Soi tin, **Then** không có chữ "trung bình" và không xếp hạng theo lương. USD vẫn loại khỏi mẫu thị trường tới khi #104 xong.

## Requirements *(mandatory)*

- **FR-001**: `parse_salary` là hàm thuần, tất định, không đọc đồng hồ hay mạng.
- **FR-002**: Mọi hằng (hệ số 0,9, cận, phiên bản) ở `[salary]` của `config/rules.toml` (AD-10); thiếu bảng hay sai kiểu thì `ConfigError` tiếng Việt.
- **FR-003**: Mã test: `ad10_gh191` (config và luật giải), `ad5_gh191` (phân vị, tất định), `ad4_gh191` (kho, ingest, aggregate, migration), `ad11_gh191` (không lưu chữ lương), `ad7_gh191` (đường đọc), `ad17_gh191` (hình response, ngưỡng, meta, fixture).
- **FR-004**: Không dùng USD, không đoán tỷ giá. Khi #104 xong, đổi luật giải và `parser_version` để tin cũ được giải lại.

## Success Criteria

- **SC-001**: Mỗi AC của #191 và AC4 của #118 có scenario và test; DEC-10 (trung vị và P25–P75, ngưỡng 30, X/30, không xếp hạng, một giá trị mỗi tin) có test.
- **SC-002**: Toàn bộ test Python xanh, `ruff` sạch, cổng kiểm pass, alembic một head (`0019_haido_fact_salary`).
