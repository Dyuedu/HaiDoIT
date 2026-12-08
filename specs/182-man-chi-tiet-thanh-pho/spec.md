# Feature Specification: Màn chi tiết thành phố

**Feature Branch**: `gh-182-man-chi-tiet-thanh-pho` (xếp trên `gh-180-chi-tiet-thanh-pho`, PR #357)

**Created**: 2026-12-04

**Status**: Implemented, chờ review và merge.

**Input**: GitHub issue [#182](https://github.com/Dyuedu/HaiDoIT/issues/182) — Open a city's detail from the map. Phục vụ story #116. API là #180, #181 (`specs/180-chi-tiet-thanh-pho/`); test theo AC là #183 (`specs/183-test-chi-tiet-thanh-pho/`).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Chọn một thành phố trên bản đồ thì mở chi tiết của nó (Priority: P1)

Người dùng ở màn Bản đồ chọn một nơi, panel bên phải đổi từ "Tin <vai trò> nằm ở đâu" thành chi tiết nơi đó: cơ cấu vai trò, tỷ lệ tin mới vào nghề, tỷ lệ remote và hybrid, cùng nguồn và ngày snapshot. Cả ba lối xem (3D, Biểu đồ 2D, Bảng) mở cùng một panel.

**Why this priority**: AC 1 của #182.

**Independent Test**: `web/tests/fr34-city-detail-screen.test.tsx`, `web/tests/fr34-city-detail-view.test.ts`.

**Acceptance Scenarios**:

1. **Given** lối 2D, **When** bấm "Chi tiết" cạnh dòng Hà Nội, **Then** panel là một vùng có tên "Chi tiết Hà Nội" (không phải hộp thoại), hiện danh sách vai trò (nhãn, tỷ trọng, số tin) đúng thứ tự API, câu "56,7% tin là Intern, Fresher, Junior" kèm số tin của thành phố, và kiểu làm việc. (AC 1)
2. **Given** lối 3D, **When** chọn cột một nơi rồi bấm "Xem chi tiết <nơi>", **Then** panel mở như trên. Chọn cột vẫn chỉ là hiện tỷ trọng. **Given** lối Bảng, **When** bấm "Xem chi tiết" ở ô tên dòng, **Then** panel mở. (AC 1)
3. **Given** panel đang mở, **When** đổi vai trò, cấp bậc hoặc số năm, **Then** `city-detail` được gọi lại với đúng bộ lọc của `city-shares` (vai trò `all` thì bỏ tham số `role`), nên cùng snapshot; response của lượt cũ về muộn bị bỏ. (AC 1)
4. **Given** panel mở, **When** bấm nơi khác, **Then** panel đổi sang nơi đó, response muộn của nơi cũ bị bỏ.
5. **Given** panel mở, **Then** panel thay "Tin <vai trò> nằm ở đâu" và chú thích của bản đồ (một chú thích nguồn duy nhất, của chi tiết). Màn hẹp thì panel nằm dưới phần hiển thị bản đồ.
6. **Given** chưa có số, **Then** panel ghi "Đang tải…". Lỗi: hiện thông báo của API, kèm "Thử lại" nếu thử lại được. `unknown_cell` (404) ghi "Chưa có tin nào ở <thành phố> với bộ lọc này", không "Thử lại". Response không đọc được ghi "Không đọc được số liệu. Thử lại sau." và cho thử lại.

---

### User Story 2 - Tin không ghi kiểu làm việc không bị tính là onsite (Priority: P1)

**Why this priority**: AC 2 của story #116, nhìn thấy trên màn.

**Independent Test**: `web/tests/fr34-city-detail-screen.test.tsx`, `web/tests/fr34-city-detail-view.test.ts`.

**Acceptance Scenarios**:

1. **Given** `work_model.status = measured`, **Then** có danh sách "Kiểu làm việc" bốn dòng theo thứ tự: Làm từ xa, Kết hợp (hybrid), Tại văn phòng, Không ghi; mỗi dòng có thanh (ẩn với trình đọc màn hình) và phần trăm bằng chữ. Danh sách chữ là bản tương đương dạng bảng của thanh. "Không ghi" luôn hiện và không cộng vào "Tại văn phòng". Lưu ý cố định (`note = unstated_not_onsite`) luôn hiện: "Tin không ghi kiểu làm việc được tính là “không ghi”, không tính là làm tại văn phòng."
2. **Given** số tin có ghi kiểu làm việc dưới ngưỡng, **Then** ba dòng Làm từ xa, Kết hợp, Tại văn phòng ghi "chưa đủ dữ liệu (X/30 tin có ghi kiểu làm việc)", X là `meta.cells[cell_id].n_by_measure.work_model_stated`; "Không ghi" vẫn có phần trăm. Khi `mostly_unstated` thì thêm câu in đậm "Phần lớn tin ở đây không ghi kiểu làm việc."
3. **Given** `status = not_measured`, **Then** chỉ hiện "Chưa đo kiểu làm việc cho snapshot này", không dòng số nào.

---

### User Story 3 - Vai trò dưới 30 tin mờ như bản đồ, bấm vai trò mở hồ sơ kỹ năng (Priority: P1)

**Why this priority**: AC 2 và AC 3 của #182.

**Independent Test**: `web/tests/fr34-city-detail-screen.test.tsx`, `web/tests/fr34-city-detail-view.test.ts`.

**Acceptance Scenarios**:

1. **Given** dòng vai trò có `share.display = low_sample_shown`, **Then** dòng có `data-low-sample="true"`, thanh mờ (opacity 0,4 như cột 3D mờ) và có đúng nhãn của bản đồ "Mới có 20 tin, chưa đủ 30 để so sánh chắc chắn" (cùng hàm `lowSampleNoteText` với `city-shares-view`). Mờ hay không do `display` của API quyết định, `n` chỉ để ghi nhãn. (AC 2)
2. **Given** một dòng vai trò, **When** bấm, **Then** mở hồ sơ kỹ năng của vai trò đó (#111) bằng `roleProfileHref(role, level)` với cấp bậc đang lọc: `/ho-so-ky-nang?role=backend&level=entry`. (AC 3)

---

### Edge Cases

- Tỷ lệ entry-level `null_data` ghi "Chưa đủ dữ liệu về tỷ lệ tin Intern, Fresher, Junior".
- Nút mở đã biến mất khi đóng (bộ lọc đang tải lại): focus về vùng trạng thái, không về `<body>`.
- Đổi bộ lọc làm panel dựng lại: không chuyển focus lần nữa (chỉ chuyển khi người dùng vừa bấm mở).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `MapScreen` giữ `selectedCity`; ba lối xem nhận `onOpenDetail`. 3D: nút "Xem chi tiết <nơi>" cho cột đang chọn (giữ cơ chế chọn cột). 2D: nút "Chi tiết" cạnh mỗi dòng (ba cột và ba dòng chú thích), không đổi máy trạng thái ghim/hiện. Bảng: nút "Xem chi tiết" trong ô tên dòng (bảng vẫn bốn cột), mọi dòng kể cả các tỉnh khác.
- **FR-002**: Panel là `<section aria-labelledby>` có tiêu đề "Chi tiết <nơi>" (`tabIndex=-1`, nhận focus khi mở), nút đóng `aria-label="Đóng chi tiết <nơi>"` cao 44px, Esc đóng từ bất kỳ đâu trên màn Bản đồ khi panel đang dựng (bộ lắng nghe ở `document`), trừ khi focus ở ô nhập hoặc ô chọn; đóng thì focus về nút đã mở nếu còn trên màn, không thì về vùng trạng thái.
- **FR-006**: Đổi bộ lọc khi panel đang mở: panel ở lại (không dựng lại, không hai pha tải) và tải lại theo bộ lọc mới. Bản đồ lỗi hoặc không đọc được thì `selectedCity` bị xóa, panel đóng. Nơi đang chọn không có cột ở bộ lọc mới: panel ở lại và ghi "Chưa có tin nào ở <nơi> với bộ lọc này" (404 `unknown_cell`), không đóng.
- **FR-007**: Thanh tỷ trọng trong panel dùng chung lớp `track` và `fill` của `share-line.module.css` với bản đồ, nên mẫu nhỏ mờ có sọc và biến thể forced-colors giống hệt bản đồ. Độ rộng thanh là giá trị API × 100%, như bản đồ, không tính thêm gì ngoài trình bày (AD-22).
- **FR-008**: Ở màn dưới 640px, nút trong ô tên dòng của bảng chỉ còn biểu tượng (chữ `sr-only sm:not-sr-only`), tên đọc được vẫn "Xem chi tiết <nơi>", đích chạm 44px, ô được phép xuống dòng.
- **FR-003**: Web không tính số (AD-22): `web/lib/city-detail-view.ts` chỉ định dạng giá trị API bằng `formatPercent`, `formatCount`, không sắp xếp lại `roles`.
- **FR-004**: Chân panel dùng `SnapshotCaption` với `snapshotCaption(meta, bộ lọc)`.
- **FR-005**: Màn 360px không cuộn ngang, đích chạm 44px (`min-h-target`), vòng focus của `globals.css`, nút biểu tượng có `aria-label` (DoD).

### Key Entities

- **CityDetailView**: kết quả của `buildCityDetailView(envelope)`: `heading`, `roles[]` (`href`, `percent`, `nText`, `lowSample`, `lowSampleNote`), `entry`, `workModel` (`rows[]`, `caveat`, `mostlyUnstated`, `notMeasured`), `caption`.

## Success Criteria *(mandatory)*

- **SC-001**: Ba AC của #182 có test (bảng ở `specs/183-test-chi-tiet-thanh-pho/spec.md`).
- **SC-002**: Các test cũ của màn Bản đồ vẫn xanh. Riêng test "Tab đi qua ..." của `fr33-map-screen.test.tsx` được sửa để bỏ qua các nút "Xem chi tiết" mới xen vào thứ tự Tab; thứ tự cũ vẫn được kiểm.
- **SC-003**: `vitest`, `tsc`, `eslint`, `next build`, cổng FR-25/31/47 xanh.

## Đợt 2026-12-08 (#139 AC2)

Sửa file chung với issue này (`tools/gates/check_gates.py`, `tools/gates/deferred.json`, test của cổng): cổng FR-22 thêm probe tín hiệu và câu nhận định, mục `FR-22` rời sổ hoãn (sổ nay `{}`). Hành vi và AC của issue này không đổi.
