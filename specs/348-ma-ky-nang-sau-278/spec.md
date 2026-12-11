# Feature Specification: Mã kỹ năng cho thẻ còn sót sau #278

**Feature Branch**: `gh-340-348-tu-vung`

**Created**: 2026-12-10

**Status**: Done (2026-12-11). AC2, AC3, AC4 kiểm bằng test và `--after`; AC1 và bảng "sau" theo vai trò kiểm trên prod 2026-12-11 (T020, số liệu trong tdd.md). AC1 sửa câu chữ 2026-12-11 với sự đồng ý của người dùng: "snapshot mới nhất" thành snapshot quyết định 2026-12-10; thẻ vượt 20 tin sau đó chuyển sang #403.

**Input**: GitHub issue [#348](https://github.com/Dyuedu/HaiDoIT/issues/348) (task, tiếp #278).

## Bối cảnh

Snapshot 2026-12-10 (prod): 6.261 tin IT trong cửa sổ 60 ngày, 1.065 khóa kỹ năng có từ 20 tin; 581 khóa đã có mã (`seed-2026-11-23`, 265 mã), 484 khóa chưa có mã. Người dùng duyệt 2026-12-10 (`quyet-dinh-2026-12-10.json`, đề xuất tóm tắt ở `de-xuat-tu-vung.md`): 326 dòng (8 mã mới, 56 bí danh, 262 loại trừ), 10 khóa `scan_skip`, bí danh của `leadership` (#340).

## Clarifications

- Tiếp cách làm của #278: dữ liệu ở `skills_seed.json` và `skills_excluded.json`, không đổi code nạp.
- `scan_skip` chỉ ảnh hưởng quét văn bản JD; thẻ của site vẫn tra ra mã.
- `notion` không thêm vào `non_technical_skills` của `config/classify.toml`: đổi file đó đổi `classify_version` và luật phân loại, ngoài phạm vi issue.
- Bằng chứng quét lại (AC4): `tests/steps/test_gh283_ingest_classify.py::test_dat29_d3_doi_tu_vung_thi_ingest_ke_tiep_quet_lai_tin_trong_cua_so` chứng minh `ingest` kế tiếp quét lại tin trong cửa sổ khi `version` đổi; quét lại trên prod đã kiểm 2026-12-11 (T020, số liệu trong tdd.md).
- Bảng "sau" theo vai trò cần chạy `skill_gaps.py` trên prod sau deploy; offline chỉ đo được mức khóa.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Mỗi thẻ hay gặp có mã hoặc lý do loại (Priority: P1)

**Independent Test**: `tests/domain/test_gh348_vocab.py`, `uv run python tools/vocab/skill_gaps.py --after specs/348-ma-ky-nang-sau-278/gaps-2026-12-10.json --min-postings 20`.

**Acceptance Scenarios**:

1. **Given** 1.065 khóa từ 20 tin ở snapshot 2026-12-10, **When** tra từng khóa, **Then** mỗi khóa có trong `lookup`/`composites` hoặc trong danh sách loại trừ với lý do; `--after` báo 0 khóa chưa có mã chưa loại trừ.
2. **Given** 262 dòng loại trừ, **When** đọc, **Then** lý do, số tin và cách viết khớp quyết định và `gaps`; khóa loại trừ không là khóa từ vựng.

### User Story 2 - Anh và Việt về một mã (Priority: P1)

**Acceptance Scenarios**:

1. **Given** mỗi dòng `alias`/`new` của quyết định, **When** tra khóa, **Then** ra đúng mã đã duyệt; dòng `exclude` không nằm trong `lookup`.
2. **Given** tám mã mới, **When** tra tên Anh, tên Việt và khóa thẻ, **Then** cùng một mã; không khóa nào thuộc hai mã.

### User Story 3 - Chữ chung chỉ tra thẻ (Priority: P2)

**Acceptance Scenarios**:

1. **Given** 10 khóa `scan_skip` của quyết định, **When** quét văn bản JD có các chữ đó, **Then** không ra lượt nhắc; tra thẻ vẫn ra mã. Thẻ mới (maven, wordpress…) vẫn được quét.

### User Story 4 - Phiên bản đổi, báo cáo tỷ lệ (Priority: P2)

**Acceptance Scenarios**:

1. **Given** từ vựng đổi, **When** đọc `version`, **Then** `seed-2026-12-10`, danh sách loại trừ `excluded-2026-12-10`, 265 mã cũ còn, thêm 8 mã.
2. **Given** `gaps-2026-12-10.json`, **When** chạy `--after`, **Then** báo số khóa và tỷ lệ lượt nhắc có mã trước và sau (62,9% đến 64,9%); bảng theo vai trò: cột "trước" từ prod, cột "sau" sau deploy (`docs/data/vocabulary.md`).

## Requirements

- **FR-001**: 8 mã mới (`maven`, `juniper`, `wordpress`, `testrail`, `notion`, `sharepoint`, `power_apps`, `wireframing`), `source` bắt đầu `gh-348`.
- **FR-002**: 56 thẻ làm bí danh của mã có sẵn; 262 thẻ vào `skills_excluded.json`.
- **FR-003**: `scan_skip` thêm 10 khóa, rồi thêm 5 khóa sau review 2026-12-10 (`may in`, `nac`, `alerting`, `authorization`, `product design`; thẻ vẫn tra ra mã); `version` đổi.

## Giới hạn đã biết

- Số tin của mỗi thẻ đổi theo từng snapshot (cửa sổ 60 ngày, tin mới vào): chỉ giữa hai snapshot liền nhau 2026-12-10 và 2026-12-11 đã có thêm 10 thẻ vượt 20 tin (ServiceNow, SIT, capacity planning, internet, phân quyền truy cập, tư duy sản phẩm, Vault, 3 thẻ "Việc làm thực tập sinh tại …" của TopCV). Vì vậy AC1 gắn với snapshot quyết định 2026-12-10, còn việc rà định kỳ nằm ở #403.
- Việc tiếp theo, ngoài phạm vi (sẽ đổi `classify_version` và phân loại lại): thêm `notion`, `sharepoint`, `wireframing`, `power_apps` vào `non_technical_skills` và `testrail` vào `qa_software_skills` trong `config/classify.toml`.
- Từ vựng này vẫn là bản mồi; bộ v1 do giảng viên duyệt (#96) chưa làm.

## Success Criteria

- **SC-001**: 0 khóa từ 20 tin chưa có mã chưa loại trừ (offline).
