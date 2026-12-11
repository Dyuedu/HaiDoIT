# Feature Specification: "Lãnh đạo" đứng riêng không phải kỹ năng lãnh đạo

**Feature Branch**: `gh-340-348-tu-vung`

**Created**: 2026-12-10

**Status**: Done (2026-12-11). AC1 kiểm bằng test. AC3: đổi phiên bản từ vựng kiểm bằng test, và `ingest` kế tiếp quét lại tin trong cửa sổ đã được chứng minh bằng `tests/steps/test_gh283_ingest_classify.py::test_dat29_d3_doi_tu_vung_thi_ingest_ke_tiep_quet_lai_tin_trong_cua_so`; quét lại trên prod kiểm 2026-12-11 (T020, số liệu trong tdd.md). AC2 đo trên mẫu thô 2026-11-05 (số liệu trong tdd.md); tác dụng thực tế nhỏ (9 tin, khoảng 0,5 điểm phần trăm).

**Input**: GitHub issue [#340](https://github.com/Dyuedu/HaiDoIT/issues/340) (task): bỏ "lãnh đạo" đứng riêng khỏi chữ được quét để mã `leadership` không phồng lên vì chữ của JD.

## Bối cảnh

Mã `leadership` có tên Việt "Lãnh đạo" (đã bỏ dấu: `lanh dao`), nên chữ này được quét trong văn bản JD. Mẫu thô 2026-11-05 (`scraper/data/raw/2026-11-05/{topdev,vietnamworks}.jsonl`, 1.784 tin có văn bản): 944 tin chứa "lanh dao" trong văn bản thô (issue ghi 986/1.784; cùng cách đếm thô), trong đó 929 là câu mẫu của VietnamWorks "chuyên gia, lãnh đạo nội bộ" (dòng quyền lợi), 6 là "ban lãnh đạo"; khoảng 8 tin thật sự đòi kỹ năng. Quyết định đã duyệt (2026-12-10): thêm `lanh dao` vào `scan_skip` (vẫn tra được thẻ của site), và thêm các bí danh nói đúng kỹ năng.

## Clarifications

- "Số tin nhắc `leadership` trước và sau" đo bằng đường quét thật của `ingest`: `requirement_text(description, ClassifyConfig)` rồi `skill_counts(...)`, tức mục yêu cầu và nhiệm vụ của JD (mục giới thiệu công ty, quyền lợi bị bỏ). Vì thế số tin còn lại sau khi cắt mục (56) nhỏ hơn nhiều so với 944 tin chứa chữ ở bất cứ chỗ nào.
- Hòa số: 986/1.784 của issue và 944 của ta đều là đếm trên văn bản thô (chủ yếu dòng quyền lợi VietnamWorks "chuyên gia, lãnh đạo nội bộ"). Trên đường ingest thật (`requirement_text` rồi `skill_counts`) chỉ 13/1.784 tin còn chứa "lanh dao" và không tin nào là câu mẫu đó; tỷ lệ tin có `leadership` đi từ 56 (3,14%) xuống 47 (2,63%). Tác dụng thực tế nhỏ: 9 tin, khoảng 0,5 điểm phần trăm.
- Mẫu đọc trường `description`, còn ingest thật đọc `coalesce(description_consolidated, description)` (`haido_core/db/scraper_source.py:109`), nên số trên prod có thể lệch nhẹ.
- Đổi `scan_skip` là đổi `skills_seed.json`; `version` đổi thì `ingest` kế tiếp quét lại các tin trong cửa sổ (#283), không cần code mới.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Cụm của công ty không thành kỹ năng (Priority: P1)

**Independent Test**: `tests/domain/test_gh340_leadership.py`.

**Acceptance Scenarios**:

1. **Given** văn bản "chuyên gia, lãnh đạo nội bộ", "Ban lãnh đạo công ty", "đội ngũ lãnh đạo", **When** quét, **Then** không ra mã `leadership`.
2. **Given** văn bản "kỹ năng lãnh đạo", "khả năng lãnh đạo", "quản lý nhóm", "tư duy lãnh đạo", "lãnh đạo nhóm", "dẫn dắt nhóm", **When** quét, **Then** ra `leadership`.
3. **Given** từ vựng hiện hành, **When** tra khóa `lanh dao`, **Then** ra `leadership` (thẻ của site vẫn có mã) nhưng không nằm trong `scan_terms`; các bí danh cũ của `leadership` còn nguyên.

### User Story 2 - Báo cáo trước và sau (Priority: P2)

**Acceptance Scenarios**:

1. **Given** mẫu thô 2026-11-05, **When** chạy `skill_counts` trên cùng văn bản mà `ingest` quét, trước và sau khi đổi từ vựng, **Then** báo cáo tỷ lệ tin có `leadership` trước và sau (xem tdd.md).

### User Story 3 - Từ vựng đổi phiên bản (Priority: P2)

**Acceptance Scenarios**:

1. **Given** `skills_seed.json` đã đổi, **When** đọc `version`, **Then** khác `seed-2026-11-23` và bằng `load_vocabulary().version`, nên `ingest` quét lại tin trong cửa sổ.

## Requirements

- **FR-001**: `lanh dao` nằm trong `scan_skip`, vẫn tra ra `leadership`.
- **FR-002**: `leadership` thêm bí danh `tu duy lanh dao`, `kinh nghiem lanh dao`, `vai tro lanh dao`, `lanh dao nhom`, `lanh dao doi`, `dan dat nhom`; bí danh cũ giữ nguyên.
- **FR-003**: `version` của từ vựng đổi (cùng đợt với #348: `seed-2026-12-10`).

## Giới hạn đã biết

- Mẫu 2026-11-05 chỉ có hai nguồn (TopDev, VietnamWorks); số liệu không thay cho đo trên prod.
- "Lãnh đạo" đứng riêng ở câu có nghĩa kỹ năng ("Có khả năng lãnh đạo" vẫn ra nhờ bí danh; "Yêu cầu: lãnh đạo" thì không). Đây là đánh đổi người dùng đã duyệt.
- Âm tính giả chấp nhận: trong 9 tin bị bỏ, khoảng 7 là nhắc công ty hoặc cấp trên ("phối hợp với lãnh đạo", "ban lãnh đạo", "hỗ trợ lãnh đạo"), còn ít nhất 2 là yêu cầu thật: "lãnh đạo và quản lý toàn bộ ..." và "lãnh đạo toàn bộ hoạt động ...". Hai tin này mất `leadership`, đã chấp nhận.
- Rủi ro chấp nhận: bí danh `lanh dao doi` có thể khớp "lãnh đạo đội bóng", `lanh dao nhom` có thể khớp "báo cáo cho lãnh đạo nhóm" (hiếm; danh sách do người dùng duyệt được giữ).

## Success Criteria

- **SC-001**: các cụm công ty không ra `leadership`, cụm kỹ năng vẫn ra (test); số tin có `leadership` trên mẫu giảm (xem tdd.md).
