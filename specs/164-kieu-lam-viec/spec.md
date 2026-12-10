# Feature Specification: Giữ kiểu làm việc của tin và đếm tỷ trọng remote, hybrid theo từng thành phố

**Feature Branch**: `gh-164-kieu-lam-viec`

**Created**: 2026-12-01

**Status**: Implemented, chờ merge. Đợt review 2026-12-01: tăng `config_version`; bốn số có thể NULL (chưa đo); `aggregate` không tính lại kiểu làm việc; luật chữ đòi ngữ cảnh làm việc. Đợt 2026-12-07 (#115, review fixes): #115 sửa 9 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); đổi 1 file test riêng của issue này; hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117): #117 sửa 11 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `haido_core/config.py`, `haido_core/db/scraper_source.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/population.py`, `haido_core/steps/aggregate.py`, `haido_core/steps/ingest.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#164](https://github.com/Dyuedu/HaiDoIT/issues/164) — Keep the work model and count the remote and hybrid share per city. Task phục vụ story [#116](https://github.com/Dyuedu/HaiDoIT/issues/116). [#180](https://github.com/Dyuedu/HaiDoIT/issues/180) và [#181](https://github.com/Dyuedu/HaiDoIT/issues/181) đọc các cột này; issue này không đổi API.

## Bối cảnh

Màn chi tiết thành phố (#116) cần biết, với một vai trò và một cấp, bao nhiêu tin làm việc từ xa, kết hợp, tại văn phòng, hoặc không nêu. Hiện kho không giữ thông tin này. Scraper có hai cột: `jobs.work_model` (chữ thô, chỉ ITviec điền: "At office", "Hybrid", "Remote") và `jobs.work_model_category` (cột do LLM điền). Người dùng chốt thiết kế ngày 2026-12-01: đọc kiểu làm việc ở bước `ingest` bằng luật có sẵn phiên bản, không dùng cột LLM, lưu vào `job_posting_facts`, rồi `aggregate` đếm bốn số cho mọi ô.

## Clarifications

- Mã kiểu: `remote`, `hybrid`, `onsite`, `unstated`. `unstated` là tin không nêu; không bao giờ đếm là `onsite`.
- Thứ tự đọc (thiết kế đã duyệt, không có nhãn LLM): (a) trường có cấu trúc của nguồn (`jobs.work_model`, bảng đóng `work_model_sources` trong `config/classify.toml`, gồm "on-site", "onsite", "remote - vietnam", "work from office"; chữ lạ thì bỏ qua và đọc chữ); (b) cụm có ngữ cảnh làm việc trong chức danh, địa điểm và cả mô tả (kể cả quyền lợi), đã bỏ dấu như bộ phân loại; (c) `unstated`.
- Luật chữ (đợt review): chữ trơn "remote", "hybrid", "onsite" không đủ; mỗi kiểu cần một mẫu có ngữ cảnh (`hybrid_patterns`, `remote_patterns`, `onsite_patterns`). Hybrid: "hybrid work/working/model/mode/policy/schedule", "làm việc hybrid", "chế độ hybrid", "hình thức (làm việc): hybrid", "work model: hybrid", "remote + office", các mẫu N ngày. Onsite: "work/working onsite|on-site|at office|in office", "full-time, on-site", "làm việc tại văn phòng", "làm việc onsite", "hình thức: onsite/tại văn phòng", "100% onsite", "office-based", "5 days onsite". Remote: "fully remote", "100% remote", "remote work/working/job/position/role", "remote-first", "làm việc từ xa", "làm việc remote", "hình thức: remote", "work from home"/"wfh". Có mẫu remote và mẫu onsite cùng lúc thì hybrid (chỉ tính mẫu có ngữ cảnh).
- Không khớp (có test): tên công ty ("Remote Inc."), "remote locations", "remote team" (đội ở xa, không phải việc), "remote control/access/debug", "hybrid lakehouse/role/data analyst/framework/development/solution", "Hybrid (Flutter, React Native)", "on-site deployment/installation/support", "onsite business trip", "kinh nghiệm làm việc tại công ty", "in office hours". "Work onsite in <nước>" là đi làm ở nước ngoài và tính `unstated` (ghi nhận, có test).
- Mẫu "N ngày" ở cả hai thứ tự, tiếng Việt và Anh ("2 days WFH", "WFH 2 ngày/tuần", "work from home 2 days a week", "onsite 3 ngày/tuần") chỉ tính hybrid khi N từ 1 đến 4, kết thúc bằng biên chữ (nên "officer" không khớp); "5 days onsite" là onsite.
- Che cụm kỹ thuật (`work_model_masks`) theo biên chữ. Hedge là cụm nhiều chữ ("hỗ trợ làm việc từ xa", "khi cần", "khi có nhu cầu", "as needed", "occasionally"...), chỉ chặn remote trong câu chứa cụm (câu kết thúc ở . ; ! ? hoặc xuống dòng); "hỗ trợ" trơn không chặn. Cụm được tìm xuyên một dấu xuống dòng (các dòng nối bằng một dấu cách).
- Kiểu làm việc và thành phố là hai tín hiệu độc lập: tin có `city = remote` (#285) chưa chắc có `work_model = remote` và ngược lại; không suy cái này từ cái kia.
- `aggregate` không bao giờ tính lại kiểu làm việc: kiểu của ô luôn là `work_model` đã lưu ở dữ kiện của tin đại diện, bất kể `classify_version` của dữ kiện; NULL tính là `unstated`. Kho không có văn bản JD nên tính lại từ chức danh và địa điểm sẽ làm mất kết quả đọc từ JD. Dữ kiện cũ được `ingest` làm mới khi `classify_version` đổi.
- Ô đếm cụm bằng đúng phép đếm của `n`, theo kiểu làm việc của tin đại diện của cụm (kể cả khi các thành viên bất đồng: đại diện thắng), như mọi chỉ số khác của ô.
- NULL khác "không nêu". `remote_n`, `hybrid_n`, `onsite_n`, `unstated_n` là số nguyên NULL được. NULL cả bốn là chưa đo (ô ghi trước 0011 hoặc bởi người ghi cũ); `unstated_n` là tin có đọc nhưng không nêu. Tỷ trọng = số đó chia `n`; ô `n = 0` không có tỷ trọng. Người đọc (#180, #181) phải coi NULL là "chưa đo", không phải 0 và không phải `unstated`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ô thành phố có đủ bốn số cộng bằng n (Priority: P1)

**Why this priority**: AC 1 của #164.

**Independent Test**: `aggregate_city_shares` (thuần), bước `aggregate` (Postgres).

**Acceptance Scenarios**:

1. **Given** snapshot có tin ở nhiều thành phố, vai trò, cấp, mốc số năm, **When** tổng hợp, **Then** mọi ô (thành phố, toàn quốc, mọi vai trò, mọi cấp lọc, mọi mốc số năm) có `remote_n + hybrid_n + onsite_n + unstated_n = n`.
2. **Given** ô Hà Nội của vai trò backend có 1 tin remote, 1 hybrid, 1 onsite, **Then** ô đó là (1, 1, 1, 0); ô toàn quốc và ô theo cấp cộng đúng theo các tin trong cấp.
3. **Given** ô không có tin, **Then** cả bốn số bằng 0.
4. **Given** bảng `stat_cells`, **When** ghi hàng mà bốn số không cộng bằng `n`, có số âm, hoặc chỉ một phần bốn số là NULL, **Then** CHECK từ chối; cả bốn NULL thì nhận (chưa đo).
5. **Given** ô cũ (ghi trước 0011 hoặc bởi người ghi cũ), **Then** cả bốn số NULL, không bị đọc thành `unstated`.
6. **Given** nhóm cấp lọc (`entry` = intern + fresher + junior), **Then** bốn số của ô `entry` cộng đúng theo các tin trong ba cấp đó.

---

### User Story 2 - Tin không nêu kiểu làm việc là "không nêu" (Priority: P1)

**Why this priority**: AC 2 của #164.

**Acceptance Scenarios**:

1. **Given** tin không có cụm nào, **Then** `work_model = unstated`, ô đếm vào `unstated_n`, không vào `onsite_n`.
2. **Given** dữ kiện cũ có `work_model` NULL, **When** `aggregate`, **Then** đếm là `unstated` (tin đã có trong kho nhưng chưa đọc; khác với ô chưa đo ở Story 1).
3. **Given** dữ kiện có `classify_version` khác hiện hành và `work_model = remote`, **When** `aggregate`, **Then** đếm là remote.

---

### User Story 3 - Đọc kiểu làm việc ở ingest (Priority: P1)

**Why this priority**: thiết kế đã duyệt.

**Acceptance Scenarios**:

1. **Given** ITviec ghi "At office" và JD viết "làm việc từ xa", **Then** `onsite` (trường có cấu trúc thắng chữ).
2. **Given** JD "Hybrid working model", "Làm việc kết hợp tại văn phòng", "3 ngày onsite, 2 ngày WFH", **Then** `hybrid`. **Given** "Fully remote", "WFH", **Then** `remote`. **Given** "Work onsite", "Làm việc tại văn phòng", **Then** `onsite`. **Given** chữ trơn "Hybrid", "Onsite" hay "Remote Inc.", **Then** `unstated`.
3. **Given** JD vừa có "làm việc tại văn phòng" vừa có "làm việc từ xa", **Then** `hybrid`.
4. **Given** "remote control", "remote desktop", "remote team", "hybrid app", "hybrid cloud", "hybrid lakehouse", "on-site deployment", **Then** `unstated`.
5. **Given** "Hỗ trợ làm việc từ xa khi cần" (một mình), **Then** `unstated`; kèm "Làm việc tại văn phòng", **Then** `onsite`. **Given** "Fully remote. Hỗ trợ team QA khi cần.", **Then** `remote` (hedge theo câu, không theo chữ "hỗ trợ").
6. **Given** `ingest`, **Then** `job_posting_facts.work_model` có giá trị. **Given** `classify_version` đổi, **Then** `ingest` phân loại lại các tin còn trong cửa sổ như #283.

## Edge Cases

- "Work onsite in <nước>" (đi làm ở nước ngoài) là `unstated`, không phải onsite; chấp nhận, có test.
- Mô tả dài hơn `max_text_chars` chỉ đọc phần đầu.
- Giới hạn đã biết: dữ kiện NULL (tin mà hàng `jobs` của scraper đã mất nên chưa bao giờ được gán nhãn lại) được đếm là `unstated`, nên ô trông như đã đo đầy đủ.

## Requirements

- **FR-001**: Bộ phân loại trả thêm `work_model`; luật nằm trong `config/classify.toml`, không trong nhánh if.
- **FR-002**: `job_posting_facts.work_model` (migration 0011), ghi bởi `ingest`; cột LLM `work_model_category` không được đọc.
- **FR-003**: `stat_cells` có `remote_n`, `hybrid_n`, `onsite_n`, `unstated_n` (NULL được; NULL cả bốn là chưa đo; CHECK như Story 1); bước `aggregate` là nơi duy nhất tính (AD-7). Không đổi API.
- **FR-004**: `classify_version` tăng (`classify-2026-12-01.2`) và `config_version` của `rules.toml` tăng (`2026-12-01.1`) cùng lúc (AD-10, #283 FR-005/kịch bản 4); fixture web sinh lại như #230 (xem data-model.md).

## Success Criteria

- **SC-001**: Mọi hàng `stat_cells` của snapshot thử có bốn số cộng bằng `n`.
- **SC-002**: Toàn bộ test xanh; `check_gates` các cổng yêu cầu đạt.

**Đợt 2026-12-08 (#125):** #125 sửa `haido_core/domain/REGISTRY.md` (thêm một câu: phép 5 có thân hàm ở `percentiles.py`). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#387, #388, #389): sửa `config/rules.toml`, `web/tests/fixtures/posting-check-backend.junior.json` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_core/db/tables.py` (thêm bảng `stat_posting_distributions`); `haido_core/db/snapshot_store.py` (`replace_stats` nhận thêm `posting_distributions` (xóa, kiểm tổng, ghi cùng transaction)); `haido_core/steps/aggregate.py` (bước `aggregate` ghi thêm phân bố số năm và số kỹ năng của ô); `tests/db/test_ad4_snapshot_schema.py` (thêm bảng vào danh sách); `tests/db/test_dat20_stat_tables.py` (head Alembic 0017 → 0018); `tests/db/test_dat29_stat_skill_rates.py` (head Alembic 0017 → 0018); `tests/db/test_fr33_stat_city_shares_level.py` (head Alembic 0017 → 0018); `tests/db/test_fr33_stat_years.py` (head Alembic 0017 → 0018); `tests/db/test_gh164_work_model_columns.py` (head Alembic 0017 → 0018); `tests/db/test_gh283_facts_labels.py` (head Alembic 0017 → 0018); `tests/db/test_gh285_fact_city.py` (head Alembic 0017 → 0018). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.
