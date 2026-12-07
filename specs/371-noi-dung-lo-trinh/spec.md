# Feature Specification: Bỏ bước giảng viên rà soát nội dung lộ trình

**Feature Branch**: `gh-371-bo-ra-soat-lo-trinh`

**Created**: 2026-12-05

**Status**: Đã làm xong, chờ merge. Đã sửa theo review 2026-12-05 (kiểm lúc nạp đầy đủ, từ vựng thật, URL, test không ghim danh sách vai trò). Đợt 2026-12-07 (#115, review fixes): #115 sửa 6 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); test riêng của issue này không đổi; hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#371](https://github.com/Dyuedu/HaiDoIT/issues/371) — DEC-14: learning-path content no longer needs a lecturer review. Quyết định của người dùng ngày 2026-12-05. #96 đóng vì đã bị thay thế.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Các issue bị ảnh hưởng đã được viết lại (Priority: P1)

Các issue từng ghi "giảng viên rà soát" là điều kiện (#121, #213, #214, #215, #216, #96) đã được sửa lời trên GitHub theo DEC-14.

**Acceptance Scenarios**:

1. **Given** các issue trên, **When** đọc thân issue, **Then** không còn điều kiện giảng viên rà soát; #96 đã đóng vì bị thay thế. Việc này đã làm xong trên GitHub trước khi bắt đầu code, nên không có test; spec của #212, #213, #216, #217 được cập nhật cùng commit này. (AC 1)

### User Story 2 - API không đọc `review`, nội dung tự kiểm lúc nạp (Priority: P1)

**Acceptance Scenarios**:

1. **Given** vai trò có trong `haido_api/content/learning_path.json`, **When** gọi `/api/v1/learning-path`, **Then** `ready` ở các cấp `entry`, `junior`, `all` (đã kiểm cho từng vai trò có nội dung) khi ô có số; không có lưu ý `draft_path`. Vai trò không có trong file vẫn `not_ready`. (AC 2)
2. **Given** một vai trò còn khóa `review` hoặc bất kỳ khóa lạ nào ngoài `skills` và `topics`, **When** nạp file, **Then** `ValueError` nêu vai trò.
3. **Given** mã kỹ năng ngoài từ vựng (đúng định dạng mà không có trong từ vựng cũng bị từ chối), lời dẫn rỗng, tài liệu thiếu `title`, `url` không phải https hay không có tên miền, hoặc kỹ năng của chủ đề không có nút, **When** nạp file, **Then** `ValueError` nêu vai trò và mã kỹ năng.
4. **Given** app demo, **When** dựng, **Then** dùng `load_sources()` như prod; không còn `DraftPathMarket`.
5. **Given** file nội dung thật, **When** nạp, **Then** giữ hai vai trò C1 `backend` và `data_engineer`, mọi vai trò nằm trong `config/rules.toml`; thêm vai trò vào file không cần sửa test.

6. **Given** file sai hình dạng (không phải object, `roles` không phải object, node hay chủ đề thiếu hoặc sai kiểu khóa, trùng mã kỹ năng, kỹ năng ở hai chủ đề, `requires` trỏ mã không có nút), **When** nạp file, **Then** luôn là `ValueError` nêu vai trò (và mã kỹ năng khi có), không bao giờ `KeyError` hay `TypeError`, vì `advisor_service` chỉ bắt `(OSError, ValueError)`.

### Edge Cases

- Giới hạn đã biết: khi ô đủ số nhưng một tổ tiên kéo vào qua `requires` không có hàng `stat_skill_rates` ở ô đó, cả lộ trình trả 404 `unknown_cell`. Probe trên dữ liệu prod 2026-12-05: mọi cấp của backend và data_engineer đều `ready`, nên chưa xảy ra. Không đổi hành vi (xem cả spec #216).
- Đồ thị trái chủ đề vẫn là `PathGraphError` như cũ.
- Vai trò trong file nhưng không có tin nào ở snapshot: vẫn 200 `ready` hay 404 theo logic cũ của `ready()` (không đổi).

## Requirements *(mandatory)*

- **FR-001**: `load_paths` đòi mỗi vai trò có đúng khóa `{skills, topics}` và chạy các kiểm tra nội dung ở trên.
- **FR-002**: `StatMarket._path_for` trả `self._paths.get(role)`; bỏ `Review`, `DRAFT_NOTE`, `RolePath.review`, `draft_path.py`.
- **FR-003**: Cổng FR-24 (`tools/gates/check_gates.py`) chấp nhận khóa vai trò `{skills, topics}`.

## Success Criteria

- `uv run pytest -q`, `ruff check .` và `tools/gates/check_gates.py` xanh (số liệu thật ở `tdd.md`).
- Test `ready` chạy cho từng vai trò có nội dung ở ba cấp `entry`, `junior`, `all` (`StatMarket`, Postgres thật) và `meta` của lộ trình `ready` được kiểm ở `test_ad17_meta_nguon_stat.py`.

## Ngoài phạm vi

- Thêm vai trò mới (#372, #373); đổi kỹ năng, lời dẫn hay tài liệu hiện có.
