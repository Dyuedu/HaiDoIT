# Feature Specification: Bậc thang cấp bậc của một vai trò

**Feature Branch**: `gh-118-bac-thang-cap-bac`

**Created**: 2026-12-08

**Status**: Đợt 2026-12-10 (#132): câu dẫn bỏ số, số tin sang ô số riêng; AC không đổi. Implemented, chờ merge (2026-12-09). AC1 đến AC5 làm xong (Python và web), kết quả ở `tdd.md`; AC4 (lương, #191) làm xong cả backend (`levels[].pay`) và màn web theo DEC-10 #136, xem `specs/191-luong-theo-cap/`.

**Input**: GitHub issue [#118](https://github.com/Dyuedu/HaiDoIT/issues/118) (story US-A9) và các task [#188](https://github.com/Dyuedu/HaiDoIT/issues/188) (hình dạng response và dữ liệu giả), [#189](https://github.com/Dyuedu/HaiDoIT/issues/189) (đếm tin mỗi cấp), [#190](https://github.com/Dyuedu/HaiDoIT/issues/190) (kỹ năng tăng tỷ lệ giữa hai cấp), [#191](https://github.com/Dyuedu/HaiDoIT/issues/191) (lương theo cấp, backend xong 2026-12-09), [#192](https://github.com/Dyuedu/HaiDoIT/issues/192) (màn hình), [#193](https://github.com/Dyuedu/HaiDoIT/issues/193) (kiểm thử).

## Bối cảnh

Sinh viên đã biết vai trò mình nhắm tới và muốn nhìn phía trước: tin của vai trò đó phân bố thế nào từ Intern đến Lead, và lên mỗi bậc thì tin đòi thêm những kỹ năng nào. Màn "bậc thang" cho sáu cấp số tin mỗi cấp, và ở mỗi bước giữa hai cấp liền kề, các kỹ năng có tỷ lệ tăng nhiều nhất kèm tỷ lệ ở hai cấp. Màn chỉ mô tả tin tuyển dụng hiện có, không dự đoán.

## Quyết định (planner chốt, 2026-12-08)

1. **Không có bảng hay migration mới cho AC1 đến AC3 và AC5** (AC4 thêm cột lương và migration 0019 ở #191, mục 9). Mọi thứ đọc từ `stat_*` có sẵn của MỘT snapshot: snapshot mà `skill-rates` dùng (đọc được mới nhất có tỷ lệ kỹ năng và nguồn). Không đọc `job_*` (AD-7). API được tính hiệu hai tỷ lệ đã lưu để chọn và xếp kỹ năng; web không tính gì (AD-22).
2. **Các cấp theo thứ tự**: `intern, fresher, junior, mid, senior, lead` (mã thô của `[labels.level]` trừ `unknown`, đọc từ cấu hình qua `ladder_levels`). Năm bước là năm cặp liền kề.
3. **Số tin mỗi cấp (AC1)**: `seniority_mix[cấp]` của ô toàn quốc, mọi cấp, mọi số năm, nhánh `all` của vai trò (ô `aggregate` ghi từ #93); thiếu khóa là 0. Kèm `n_total` = `n` của ô đó (gồm cả tin chưa ghi cấp). Đây là SỐ ĐẾM (`Ordinal`, như số tin người mới ở #144), không bị ẩn dưới ngưỡng: `display_policy` chỉ ẩn tỷ lệ, tỷ trọng và phân vị, không ẩn số đếm. AC1 đòi "số tin ở mỗi cấp" nên cấp có 8 tin hiện "8 tin".
4. **Cỡ mẫu của một bước (AC2, AC3)**: `n_scanned` của `stat_skill_rates` ở ô `(vai trò, cấp thô, nhánh all, mọi số năm, toàn quốc)`; ô chưa có hàng tỷ lệ là 0. Bước `ok` khi CẢ HAI cấp có `n_scanned >= min_sample` (30, qua `suppression_for`, nơi duy nhất so với ngưỡng); không thì `not_enough_data` và màn ghi "Chưa đủ dữ liệu (X/30)" cho từng cấp dưới ngưỡng. Ngưỡng tính trên số tin đã quét kỹ năng, không trên số tin của cấp.
5. **Kỹ năng tăng của bước `ok`**: kỹ năng có tỷ lệ cấp trên LỚN HƠN cấp dưới (bằng hay giảm thì không vào); xếp theo mức tăng giảm dần, rồi tỷ lệ cấp trên giảm dần, rồi mã tăng dần; tối đa 5 (`RISE_LIMIT`, trong schema như `PAIR_LIMIT`). Mỗi mục: `skill {code, name_vi}`, `lower` và `upper` là `Stat` `skill_rate` của hai ô cấp. Response KHÔNG có hiệu hai tỷ lệ; màn chỉ in hai tỷ lệ. Kỹ năng thiếu hàng ở cấp dưới có tỷ lệ 0 ở đó. Bước `ok` có thể có `skills = []`. Mã đã lưu mà từ vựng hiện hành không còn bị bỏ trước khi xếp và cắt (như #117), không là 500.
6. **API**: `GET /api/v1/level-ladder?role=<RoleCode>`; `all` và mã lạ là 422; không có snapshot đọc được có tỷ lệ kỹ năng hoặc không có ô mọi cấp của vai trò: 404 `unknown_cell`. Cùng nguồn với `skill-rates` (không thêm biến môi trường). `Envelope[LevelLadderData]`; `meta.cells` có ô vai trò (`vn.<vai trò>`) và ô từng cấp (`vn.<vai trò>.<cấp>`, `n` = số tin của cấp, `n_by_measure.skill_count` = `n_scanned`). Tên ô của vai trò theo quy ước hiện có (`vn.<vai trò>` là mọi cấp, như `skill-rates`), không phải `vn.<vai trò>.all`.
7. **Dùng chung `build_level_ladder`** (`haido_api/level_ladder.py`) cho `StatMarket` và `FakeMarket`, nên cùng thứ tự, giới hạn, ngưỡng.
8. **Bản giả**: khóa `level_ladder` của `fake_market.json` = `{vai trò: {cấp: {n_scanned, n_with{kỹ năng: số tin}}}}`; số tin mỗi cấp lấy từ `seniority_mix` của ô `vn.<vai trò>` đã có; tỷ lệ = `n_with / n_scanned`. Vai trò không có mục coi như chưa quét cấp nào (mọi bước `not_enough_data`). `backend` có hai bước `ok`, một bước có hơn 5 kỹ năng tăng; `data_engineer` không bước nào đủ mẫu.
9. **AC4** (cập nhật 2026-12-09): DEC-10 #136 đã chốt quy tắc lương đăng; #191 thêm `levels[].pay = {status, n_stated, p25, p50, p75}` vào response (đọc từ `stat_posting_distributions`, thước `salary`; ok từ 30 tin ghi lương, dưới đó "chưa đủ dữ liệu" kèm `n_stated`). Chi tiết ở `specs/191-luong-theo-cap/spec.md`. Màn web của AC4 làm cùng #191 (cột lương và ghi chú dưới bảng).
10. **AC5**: không có trường nào về thời gian lên cấp hay xác suất; chữ trên màn không chứa các từ cấm (xem Clarifications) và có câu "Đây là mô tả tin tuyển dụng hiện có, không phải dự đoán."
11. **Web** (tác nhân web làm): trang `/bac-thang-cap-bac?role=<role>`; hồ sơ kỹ năng có liên kết "Xem từ Intern lên Lead" cạnh liên kết cặp kỹ năng.

## Clarifications

- Ngưỡng 30 của một bước (AC2, AC3) tính trên số tin **đã đọc được kỹ năng** (`n_scanned`) của từng cấp, không trên tổng số tin của cấp. Người dùng (product owner) chốt ngày 2026-12-08; lời AC của #118 và #190 đã sửa thành "postings read for skills" (cùng lúc sửa #117, #186 cho thống nhất). Trên snapshot prod 2026-12-08, cả 126 ô có `n_scanned` bằng `n`.
- Chữ hiển thị (web) không được chứa: "năm", "tháng", "mất bao lâu", "thời gian", "khả năng", "cơ hội", "xác suất", "dự kiến", "sẽ lên", "thăng tiến nhanh", và các cụm tần suất của FR-23 ("phần lớn", "đa số", "phổ biến", "hay gặp", "thường gặp", "nhiều tin", "mọi tin", "hầu hết", "thường chạy"). Câu "không phải dự đoán" cố ý có chữ "dự đoán" (phủ định), không nằm trong danh sách cấm.
- `levels[].count` có thể lớn hơn `n_scanned` (tin chưa quét kỹ năng); `n_scanned > count` là dữ liệu hỏng (lỗi máy chủ). Mọi hàng của một ô cùng `n_scanned` (#101); khác nhau là lỗi máy chủ, không chọn ngầm một giá trị.
- Cấp lạ trong `seniority_mix` (ngoài thang và ngoài `unknown`) bị bỏ khỏi thang và khỏi `meta.cells`, ghi cảnh báo (đổi ngày 2026-12-08 sau review: trước đó là ValueError và 500 cho mọi lượt xem của vai trò). `n_total` vẫn là `n` của ô.
- AC5 cấm chữ dự đoán, không cấm TÊN kỹ năng: kỹ năng `time_management` của từ vựng có `name_vi` "Quản lý thời gian" chứa "thời gian". Test AC5 của web quét chữ của trang/view TRỪ tên kỹ năng (phần tử `data-skill-name`, trường `name`); test API quét mọi chuỗi của `data` và `meta.coverage_notes[].text` trừ `skill.name`.
- Fixture web (`web/tests/fixtures/level-ladder-*.json`) là response của API giả, không viết tay: `level-ladder-backend.json` (13 / 7 / 32 / 65 / 40 / 0 tin; hai bước `ok` Junior→Mid và Mid→Senior mỗi bước cắt 5 kỹ năng từ hơn 5 kỹ năng tăng; ba bước `not_enough_data`) và `level-ladder-data_engineer.not-enough.json` (cả năm bước `not_enough_data`). `tests/api/test_ad17_web_fixtures.py` so từng file với response.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Thấy số tin mỗi cấp từ Intern đến Lead (Priority: P1)

**Why this priority**: AC1 của #118, #188, #189.

**Independent Test**: `tests/api/test_gh118_level_ladder.py::test_ad17_gh118_ac1_*`, `test_gh118_level_ladder_stat.py::test_ad17_gh118_ac1_*`, `test_gh118_level_ladder_builder.py::test_ad17_gh118_ac1_*`; web: `web/tests/gh118-*`.

**Acceptance Scenarios**:

1. **Given** ô `vn.backend` có `seniority_mix = {intern 13, fresher 7, junior 32, mid 65, senior 40}`, **When** gọi `GET /api/v1/level-ladder?role=backend`, **Then** `levels` có đúng sáu cấp theo thứ tự với `count` 13, 7, 32, 65, 40 và 0 cho Lead (thiếu khóa là 0); `n_total = 157`.
2. **Given** một cấp có dưới 30 tin (Intern 13), **Then** `count` vẫn là 13, không bị ẩn.
3. **Given** tin chưa ghi cấp (`unknown`), **Then** nằm trong `n_total` nhưng không trong sáu cấp.
4. **Given** `role=all` hoặc mã lạ hoặc thiếu `role`, **Then** 422; vai trò không có ô mọi cấp ở snapshot: 404 `unknown_cell`.

### User Story 2 - Bước đủ mẫu cho thấy kỹ năng tăng với hai tỷ lệ (Priority: P1)

**Why this priority**: AC2 của #118, #190.

**Independent Test**: `test_gh118_level_ladder_builder.py::test_ad17_gh118_ac2_ac3_*`, `test_ad5_gh118_*`, `test_gh118_level_ladder.py::test_ad17_gh118_ac2_*`, `test_gh118_level_ladder_stat.py::test_ad17_gh118_ac2_ac3_*`, `test_ad5_gh118_*`.

**Acceptance Scenarios**:

1. **Given** Junior 32 và Mid 60 tin đã quét, **When** gọi API, **Then** bước Junior→Mid là `ok`, có tối đa 5 kỹ năng, mỗi mục có `lower` và `upper` (`skill_rate`, `shown`, ô của cấp dưới và cấp trên) với `upper > lower`.
2. **Given** hơn 5 kỹ năng tăng, **Then** chỉ 5 kỹ năng đầu theo mức tăng giảm dần, tỷ lệ cấp trên giảm dần, mã tăng dần; hòa hết thì theo mã.
3. **Given** kỹ năng có tỷ lệ bằng hoặc giảm, **Then** không có trong bước.
4. **Given** bước `ok` mà không kỹ năng nào tăng, **Then** `status = ok`, `skills = []`.
5. **Given** mã kỹ năng đã lưu không còn trong từ vựng, **Then** bị bỏ trước khi xếp và cắt 5; response 200.
6. **Given** bản thật được gieo đúng số của bản giả (`seniority_mix`, `n_scanned`, `n_with` từng cấp), **Then** `data` của hai bản bằng nhau (`test_gh118_level_ladder_stat.py::test_ad17_gh118_ban_that_va_ban_gia_cung_so_thi_cung_data`).
7. **Given** `seniority_mix` có một cấp lạ (ngoài thang, không phải `unknown`), **Then** cấp lạ bị bỏ, ghi cảnh báo, response 200 (không 500).

### User Story 3 - Bước thiếu mẫu nói "chưa đủ dữ liệu (X/30)" (Priority: P1)

**Why this priority**: AC3 của #118.

**Independent Test**: `test_gh118_level_ladder_builder.py::test_ad17_gh118_ac2_ac3_buoc_ok_khi_ca_hai_cap_tu_30`, `test_gh118_level_ladder.py::test_ad17_gh118_ac3_*`, `test_gh118_level_ladder_stat.py::test_ad17_gh118_ac2_ac3_*`.

**Acceptance Scenarios**:

1. **Given** cả hai cấp có đúng 30 tin đã quét, **Then** bước `ok`; một cấp có 29 thì `not_enough_data`, `skills = []`.
2. **Given** Senior có 31 tin nhưng chỉ 29 đã quét, **Then** bước Mid→Senior là `not_enough_data` (ngưỡng tính trên `n_scanned`).
3. **Given** bước `not_enough_data`, **Then** `levels[].n_scanned` cho X của từng cấp để màn ghi "Chưa đủ dữ liệu (X/30)" với cấp dưới ngưỡng; cấp chưa có hàng tỷ lệ là 0/30.
4. **Given** vai trò không bước nào đủ mẫu (`data_engineer`), **Then** 200 với năm bước `not_enough_data` và số đếm đủ.

### User Story 4 - Lương theo cấp (Priority: P1, backend và web xong 2026-12-09 ở #191)

**Why this priority**: AC4 của #118, task #191. DEC-10 #136 đã chốt (2026-12-09).

**Independent Test**: `tests/api/test_gh191_level_pay_builder.py`, `tests/api/test_gh191_level_pay.py`, `tests/steps/test_gh191_*` (xem `specs/191-luong-theo-cap/tdd.md`); web: `web/tests/gh191-level-ladder-pay.test.tsx`.

**Acceptance Scenarios**:

1. **Given** một cấp có từ 30 tin (cụm) ghi lương dạng số, **Then** `levels[].pay.status = ok` với P25, trung vị, P75 (VND một tháng) và `n_stated`; **Given** dưới 30, **Then** `not_enough_data` với `n_stated` (X của X/30) và không có số thay thế. Xem Scenario 1 và 2 của `specs/191-luong-theo-cap/spec.md`.
2. **Given** màn bậc thang, **Then** bảng có cột "Lương đăng tuyển": cấp `ok` in "P25–P75 triệu, trung vị P50 triệu (n_stated/count tin ghi lương)" (một giá trị khi hai đầu bằng nhau), cấp chưa đủ in "Lương: chưa đủ dữ liệu (n/30 tin ghi lương)"; ghi chú dưới bảng nói lương đăng tuyển không phải lương thực nhận, đơn vị VND mỗi tháng, chưa gồm tin USD. Xem Scenario 7 của `specs/191-luong-theo-cap/spec.md`.

### User Story 5 - Không dự đoán (Priority: P1)

**Why this priority**: AC5 của #118.

**Independent Test**: `test_gh118_level_ladder.py::test_ad17_gh118_ac4_khong_co_luong_trong_response_va_ac5_khong_co_truong_du_doan` và `test_ad17_gh118_ac5_hinh_response_la_dung_cac_khoa_va_chu_khong_co_tu_cam` (API); web: `web/tests/gh118-*` (chữ trên màn, có ca "Quản lý thời gian").

**Acceptance Scenarios**:

1. **Given** response, **Then** không có trường thời gian, xác suất hay lương.
2. **Given** trang `/bac-thang-cap-bac?role=backend` với fixture, **Then** chữ của trang (bỏ các phần tử `data-skill-name`, tức tên kỹ năng) không chứa từ cấm ở "Clarifications" và có câu "Đây là mô tả tin tuyển dụng hiện có, không phải dự đoán."
3. **Given** một bước có kỹ năng `time_management` ("Quản lý thời gian"), **Then** trang vẫn in đúng tên đó, và chữ còn lại của trang (không kể tên kỹ năng) vẫn qua AC5; tên kỹ năng không bị coi là lời dự đoán.
4. **Given** response, **Then** `data`, `levels[]`, `steps[]`, `skills[]` và `skill` có đúng các khóa của hợp đồng (không thừa trường), và mọi chuỗi của `data` (trừ `skill.name`) cùng `meta.coverage_notes[].text` không chứa từ cấm tiếng Việt.

### User Story 6 - Ràng buộc kiến trúc (Priority: P2)

**Why this priority**: AC của #193, AD-5, AD-7, AD-17, AD-22.

**Independent Test**: `tests/tools/test_gh118_ad7.py`, `tests/api/test_ad17_*.py`, `test_gh118_level_ladder_stat.py::test_ad7_gh118_*`, `web/tests/gh118-*` (`ad22`).

**Acceptance Scenarios**:

1. **Given** API, **Then** đường đọc thang (`level_ladder`, `_ladder_cell`, `_ladder_rates`, `_ladder_scanned`) không `MAX/MIN/SUM/AVG/COUNT/GROUP BY`, không nhắc `job_*`, và SQL thực chạy chỉ chạm `stat_*`.
2. **Given** hai snapshot, **Then** response lấy MỘT snapshot, chính snapshot của `skill-rates`, không trộn.
3. **Given** mọi `Stat` của response, **Then** `display` khớp `suppression_for` trên `skill_count` của ô.
4. **Given** web, **Then** không phép tính nào trên số của API (AD-22): in `lower` và `upper`, không tính hiệu, không sắp xếp lại.

## Requirements *(mandatory)*

- **FR-000**: `LADDER_LEVELS` của `web/lib/level-ladder.ts` chép tay sáu cấp của cấu hình; `test_gh118_level_ladder.py::test_ad17_gh118_ladder_levels_cua_web_bang_config` so với `ladder_levels` để hai nơi không lệch.
- **FR-001**: `build_level_ladder` ở `haido_api/level_ladder.py` là nơi duy nhất đặt trạng thái bước, thứ tự, giới hạn và cắt mã lạ; không đọc DB.
- **FR-002**: `StatMarket.level_ladder` chỉ đọc `stat_cells` và `stat_skill_rates` của snapshot `_latest_with_skill_rates`.
- **FR-003**: Mã yêu cầu: không có FR nào cho thang cấp bậc (US-A9); mọi test của #118 mang một mã AD thật nó bảo vệ cộng số issue: `ad17_gh118` (hình response, ngưỡng, ô, fixture web), `ad5_gh118` (thứ tự, chỉ kỹ năng tăng, giới hạn), `ad7_gh118` (chỉ đọc `stat_*`, không gộp), `ad22_gh118` (hai tỷ lệ, không hiệu). Test web ghi mã ở đầu tên.

## Success Criteria

- **SC-001**: Mỗi AC của #118 (AC1, AC2, AC3, AC5) có ít nhất một scenario và một test; AC4 có scenario và test ở backend và web (#191).
- **SC-002**: Toàn bộ test Python và vitest xanh; `tools/gates/check_gates.py` pass; `ruff` sạch; alembic không đổi head (đợt 2026-12-09: head thành `0019_haido_fact_salary` do #191).

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json`, `haido_api/schemas/market.py` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#139 AC2)

Sửa file chung với issue này (`tools/gates/check_gates.py`, `tools/gates/deferred.json`, test của cổng): cổng FR-22 thêm probe tín hiệu và câu nhận định, mục `FR-22` rời sổ hoãn (sổ nay `{}`). Hành vi và AC của issue này không đổi.

**Đợt 2026-12-08 (#125):** #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `posting-check`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `docs/api/openapi.json`, `docs/api/envelope-meta.md`, `tests/api/test_ad17_ordinal_allowlist.py` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

AC4 làm ở backend theo DEC-10 #136: `levels[].pay` (`LadderPay`: `status`, `n_stated`, `p25`, `p50`, `p75`) trong response, `meta.cells[cấp].n_by_measure.salary`, bản giả có phân bố lương trong `fake_market.json` (backend: Junior 30 ok, Mid 52 ok, Senior 29 chưa đủ, Intern 4, Fresher 3, Lead 0), fixture web `level-ladder-*.json` sinh lại. Các AC1, AC2, AC3, AC5 không đổi; hai test cũ đổi theo hình mới (tập khóa của `levels[]`, `n_by_measure` có thêm `salary`). Status: AC4 xong cả backend và màn web (cùng ngày, thay đổi #191).

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
