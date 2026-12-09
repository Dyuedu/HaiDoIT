# Feature Specification: Tỷ trọng tin entry yêu cầu tiếng Anh, tiếng Nhật theo vai trò

**Feature Branch**: `gh-115-ngoai-ngu`

**Created**: 2026-12-07

**Status**: Implemented, chờ merge (2026-12-07). Đã sửa theo review 2026-12-07 (luật đọc ngoại ngữ, `n_entry`, tiêu điểm Thử lại, mã test); Postgres thật đã chạy trong đợt review, xem `tdd.md`. Đợt 2026-12-08 (#117): #117 sửa 26 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117, web): #117 sửa 2 file web mà issue này từng đụng (chỉ thêm; chi tiết ở plan.md và tdd.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117, fixture web): #117 thêm bốn ca `skill-pairs` vào `tests/api/test_ad17_web_fixtures.py` (chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#118): #118 sửa 13 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `haido_core/config.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/envelope.py`, `haido_core/domain/population.py`, `haido_core/steps/aggregate.py`, `haido_core/steps/ingest.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#115](https://github.com/Dyuedu/HaiDoIT/issues/115) (story US-A6) và các task [#175](https://github.com/Dyuedu/HaiDoIT/issues/175), [#176](https://github.com/Dyuedu/HaiDoIT/issues/176), [#177](https://github.com/Dyuedu/HaiDoIT/issues/177), [#178](https://github.com/Dyuedu/HaiDoIT/issues/178), [#179](https://github.com/Dyuedu/HaiDoIT/issues/179).

## Bối cảnh

Sinh viên chọn một vai trò ở màn "Hồ sơ kỹ năng" và muốn biết trong tin tuyển dụng nhóm entry (intern, fresher, junior) của vai trò đó, bao nhiêu tin đòi tiếng Anh hoặc tiếng Nhật, bao nhiêu chỉ ghi là điểm cộng, bao nhiêu không nhắc.

## Quyết định (người dùng chốt mặc định, 2026-12-07)

1. **Bộ phân loại theo luật, không dùng mô hình.** #176 ghi "extends #95" nhưng không AC nào đòi mô hình; việc đọc ngôn ngữ làm ở bước `ingest`, nơi JD còn trong bộ nhớ và không bao giờ được lưu (AD-11). Không phụ thuộc #95. Luật nằm trong `config/classify.toml` mục `[languages]`, có phiên bản (`classify_version` tăng).
2. **Mục "Ngoại ngữ"** nằm ở `web/app/ho-so-ky-nang`, dùng vai trò đang chọn ở đó.
3. **Chỉ nhóm entry** (`level_groups.entry`), toàn quốc. Không có ô theo thành phố hay cấp riêng.
4. **Cổng 30 tính trên `n_scanned`** (số tin entry đã đọc được ngoại ngữ), không phải `n` của ô (quyết định ở #115 AC3, 2026-12-07). Đây là cách trung thực: tin thiếu văn bản JD không có nhãn nên không thể nằm trong mẫu số. Để người dùng thấy khoảng cách, response mang thêm `data.n_entry` (số tin entry của vai trò, bằng `meta.cells[cell_id].n`) và màn ghi "Đọc được X/Y tin entry" khi X < Y, cạnh các tỷ trọng hoặc cạnh câu "Chưa đủ dữ liệu (X/30)". Ví dụ: 140 tin entry mà chỉ đọc được 20 thì màn ghi "Chưa đủ dữ liệu (20/30)" và "Đọc được 20/140 tin entry". AC3 của #115 ("dưới 30 thì nói chưa đủ dữ liệu") vẫn đúng, đọc là "dưới 30 tin đọc được".
5. **Snapshot ngoại ngữ có thể cũ hơn snapshot `skill-rates`.** `_latest_with_language_shares` lấy snapshot đã công bố mới nhất có hàng `stat_language_shares`; snapshot mới hơn chưa có hàng ngoại ngữ (ví dụ chưa chạy lại `aggregate` sau migration 0012) bị bỏ qua. Giữ hành vi này (đúng hơn là báo lỗi cả mục). `meta.snapshot_date` của response là ngày của snapshot ngoại ngữ, và màn in đúng ngày đó ở dòng "Cập nhật", không lấy ngày của `skill-rates`. Có test ở `test_gh115_language_shares_stat.py` (API) và `gh178-language-shares-screen.test.tsx` (màn).
6. **Mục Ngoại ngữ có dòng trạng thái riêng** (`role="status"`, `tabIndex=-1`): bấm "Thử lại" ở mục này chuyển tiêu điểm về dòng đó, như "Thử lại" của kỹ năng (mẫu `statusRef`).

## Clarifications

- Ba mức: `required` (bắt buộc), `plus` (điểm cộng), `absent` (không nhắc). Tin nhắc cả hai thì "bắt buộc" thắng.
- Điểm cộng nhận ra theo câu (hoặc mệnh đề), hoặc theo tiêu đề gần nhất ("Nice to have", "Ưu tiên"...). Cụm phủ định ("not required", "không yêu cầu", "not mandatory", "not a must", "not essential", "optional", "no ... required") chỉ bỏ lượt nhắc trong mệnh đề của nó.
- Mệnh đề tách ở dấu phẩy, dấu chấm phẩy và "nhưng", "but", "however". "Không yêu cầu tiếng Nhật nhưng tiếng Anh tốt" cho tiếng Anh bắt buộc, tiếng Nhật không nhắc. Nếu mệnh đề phủ định ngay trước "nhưng/but" và mệnh đề sau không nhắc ngôn ngữ nào, mệnh đề sau nói tiếp về ngôn ngữ đó ("Tiếng Anh không cần giỏi, nhưng cần đọc tài liệu" thì tiếng Anh là bắt buộc).
- Điểm cộng lan sang các mệnh đề sau trong câu ("Ưu tiên có tiếng Anh, tiếng Nhật") nhưng không qua dấu chấm phẩy, và dừng ở mệnh đề có chữ bắt buộc (yêu cầu, bắt buộc, must, required): "Ưu tiên tiếng Nhật; yêu cầu tiếng Anh" cho tiếng Nhật điểm cộng, tiếng Anh bắt buộc.
- Chữ điểm cộng trong ngoặc cạnh cấp chứng chỉ (N1 đến N5, điểm TOEIC, IELTS) không biến ngôn ngữ thành điểm cộng: "Tiếng Nhật N2 (ưu tiên N1)" là bắt buộc; "Tiếng Anh (ưu tiên)" là điểm cộng.
- Tiêu đề mục: dòng kết thúc bằng dấu hai chấm, dòng "Từ khóa: nội dung" ("Ngoại ngữ: ...", thêm các khóa "ngoại ngữ", "ngôn ngữ", "languages"), hoặc dòng tựa không phải gạch đầu dòng, tối đa 3 chữ, không nêu tên ngôn ngữ ("About the role"). Mọi tiêu đề đều đặt lại điểm cộng theo mục. Dòng mở đầu bằng chữ điểm cộng mà nêu tên ngôn ngữ ("Ưu tiên tiếng Nhật") là một câu, không phải tiêu đề, nên điểm cộng không lan xuống dòng sau. Quyết định cho "Ưu tiên:" rồi "- Kinh nghiệm Java" rồi "Ngoại ngữ:" rồi "- Tiếng Nhật": tiêu đề "Ngoại ngữ:" đặt lại điểm cộng nên tiếng Nhật là **bắt buộc** (có test). Đánh đổi: JD ghi mục "Ngoại ngữ:" nằm dưới "Ưu tiên:" mà thật ra là điểm cộng sẽ bị đọc thành bắt buộc; chọn hướng này vì mục có tên riêng thường tự đứng.
- Cấp N1 đến N5 chỉ tính là tiếng Nhật khi cùng câu có chữ chỉ tiếng Nhật (tiếng Nhật, Nhật ngữ, Nhật Bản, Japan, Japanese, JLPT). "tiếng", "cấp", "level" trần không đủ: "Tiếng Anh tốt, đạt cấp N2 về Docker" không có tiếng Nhật. Hệ quả: "Có chứng chỉ N3 là lợi thế" (không có chữ Nhật) không còn là tiếng Nhật; ca đó đổi thành "Có chứng chỉ JLPT N3 là lợi thế" trong bộ câu có nhãn.
- Ngữ cảnh thị trường hoặc quốc tịch không tính: "Japanese market", "Japanese customers", "Japanese company", "onsite in Japan" không làm tin thành yêu cầu tiếng Nhật. "Japanese" trơn cần một cue (cued_terms) như "proficiency", "JLPT", "N2". Tin chỉ ghi "onsite ở Nhật" vẫn là `absent` (đã ghi, có test).
- Cột `job_posting_facts.languages` NULL cho dữ kiện cũ và cho tin không có văn bản; NULL khác "không nhắc" và không được đếm vào mẫu. `n_scanned` là số cụm có dữ kiện được đọc ngoại ngữ ở phiên bản hiện hành.
- Phần trăm do API chia (Hamilton, số dư lớn nhất, hòa thì theo thứ tự cố định bắt buộc, điểm cộng, không nhắc) để ba số cộng đúng 100 và ba tỷ trọng cộng đúng 1.0 khi cộng float. Web chỉ đọc số.
- Dưới `display_policy` (30) API trả `status = not_enough_data`, có `n`, không có tỷ trọng; web ghi "Chưa đủ dữ liệu (X/30)". Đúng 30 là đủ mẫu.
- Mã yêu cầu: **không có FR nào cho tỷ trọng ngoại ngữ (US-A6)**. FR-19 trong PRD là lộ trình học chung, không phải số ngoại ngữ; bản đầu ghi nhầm FR-19. Test mang mã AD thật nó bảo vệ cộng số issue: `ad17_gh175` (hình response, Stat, ngưỡng mẫu), `ad11_gh176` (phân loại, kho không chứa JD), `ad7_gh177` (tổng hợp vào `stat_*`), `ad22_gh178` (màn chỉ in số của API). FR-36 (ghi n và ngày snapshot) giữ nguyên cho dòng "Tính trên n tin · Cập nhật".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Đủ mẫu thì thấy ba mức cho mỗi ngôn ngữ (Priority: P1)

**Why this priority**: AC 1 của #115, AC 1 của #175, AC 1 của #177, AC 1 của #178.

**Independent Test**: `tests/api/test_gh115_language_shares.py`, `tests/domain/test_gh115_language_aggregate.py`, `web/tests/gh178-*`.

**Acceptance Scenarios**:

1. **Given** vai trò có 52 tin entry, **When** gọi `GET /api/v1/language-shares?role=backend`, **Then** mỗi ngôn ngữ (english, japanese) có đủ ba mức, mỗi mức có số tin và tỷ trọng, ba tỷ trọng cộng đúng 1.0.
2. **Given** dữ liệu giả có sẵn, **When** màn gọi API, **Then** thấy dữ liệu (AC 2 của #175).
3. **Given** đủ mẫu, **When** mở mục Ngoại ngữ, **Then** mỗi ngôn ngữ có thanh ba phần và bảng cùng số, kèm n và ngày snapshot.

### User Story 2 - Tin chỉ ghi điểm cộng không bị đếm là bắt buộc (Priority: P1)

**Why this priority**: AC 2 của #115, AC 1 của #176, AC 2 của #177.

**Independent Test**: `tests/domain/test_gh115_languages.py` (bộ câu có nhãn, 38 ca đầu và các ca của đợt review 2026-12-07), `test_gh115_language_aggregate.py`, `tests/steps/test_gh115_language_steps.py`.

**Acceptance Scenarios**:

1. **Given** câu "English is a plus", **When** phân loại, **Then** `plus`, không phải `required`.
2. **Given** tin không nhắc ngôn ngữ, **Then** `absent`, khác với NULL (chưa đọc) và khác `required`.
3. **Given** tin điểm cộng, **When** `aggregate`, **Then** nằm ở `n_plus`.

### User Story 3 - Dưới 30 tin thì nói chưa đủ dữ liệu (Priority: P1)

**Why this priority**: AC 3 của #115, AC 2 của #178.

**Independent Test**: `test_gh115_language_shares.py`, `web/tests/gh178-language-shares-screen.test.tsx`.

**Acceptance Scenarios**:

1. **Given** vai trò có 20 tin entry, **Then** API trả `not_enough_data` với `n = 20`, không tỷ trọng; màn ghi "Chưa đủ dữ liệu (20/30)".
2. **Given** đúng 30 tin, **Then** đủ mẫu.

### User Story 4 - Ràng buộc kiến trúc (Priority: P2)

**Why this priority**: AC của #179 và AD-7, AD-11, AD-22.

**Acceptance Scenarios**:

1. API chỉ đọc bảng `stat_*`, không chạm `job_*` (AD-7).
2. Kho không chứa văn bản JD; cột `languages` chỉ mang mã ngôn ngữ và mức (AD-11).
3. Web không có phép tính trên số của API (AD-22).

## Ánh xạ AC sang test

| AC | Test |
|---|---|
| #115 AC1, #175 AC1, #177 AC1 | `test_ad17_gh175_ba_ty_trong_cua_moi_ngon_ngu_cong_dung_1_0`, `test_ad17_gh175_chia_phan_tram_cong_dung_100_voi_moi_bo_dem`, `test_ad17_gh175_ba_phan_cong_dung_1_0_va_dem_khop_bang` |
| #115 AC2, #176 AC1, #177 AC2 | `test_ad11_gh176_phan_loai_ngoai_ngu_theo_bo_cau_co_nhan`, `test_ad7_gh177_tin_diem_cong_khong_bi_dem_la_bat_buoc`, `test_ad17_gh175_tin_diem_cong_nam_o_diem_cong_khong_nam_o_bat_buoc` |
| #176 AC2 | `test_ad11_gh176_ingest_luu_languages_theo_tung_tin` |
| #115 AC3, #178 AC2 | `test_ad17_gh175_duoi_30_tra_not_enough_data`, web `ad22 gh178: dưới 30 chỉ có 'Chưa đủ dữ liệu (20/30)'` |
| #175 AC2 | `test_ad17_gh175_moi_phan_tram_la_stat_cung_o_va_display_theo_cho_mau` và fixture web khớp API giả |
| #178 AC1 | web `ad22 gh178: đủ mẫu thì mỗi ngôn ngữ có ba mức...` |

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json`, `haido_api/schemas/market.py` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi.

**Đợt 2026-12-08 (#125):** #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `posting-check`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `config/rules.toml`, `docs/api/openapi.json`, `docs/api/envelope-meta.md`, `tests/api/test_ad17_ordinal_allowlist.py`, `web/tests/fixtures/posting-check-backend.junior.json` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_core/db/tables.py` (thêm bảng `stat_posting_distributions`); `haido_core/db/snapshot_store.py` (`replace_stats` nhận thêm `posting_distributions` (xóa, kiểm tổng, ghi cùng transaction)); `haido_core/steps/aggregate.py` (bước `aggregate` ghi thêm phân bố số năm và số kỹ năng của ô); `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)); `tests/db/test_ad4_snapshot_schema.py` (thêm bảng vào danh sách); `tests/db/test_dat20_stat_tables.py` (head Alembic 0017 → 0018); `tests/db/test_dat29_stat_skill_rates.py` (head Alembic 0017 → 0018); `tests/db/test_fr33_stat_city_shares_level.py` (head Alembic 0017 → 0018); `tests/db/test_fr33_stat_years.py` (head Alembic 0017 → 0018); `tests/db/test_gh115_language_columns.py` (head Alembic 0017 → 0018); `tests/db/test_gh164_work_model_columns.py` (head Alembic 0017 → 0018); `tests/db/test_gh283_facts_labels.py` (head Alembic 0017 → 0018); `tests/db/test_gh285_fact_city.py` (head Alembic 0017 → 0018). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
