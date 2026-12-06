# Tasks: Production không bao giờ phục vụ fixture giả của thị trường

**Input**: `specs/309-prod-khong-doc-du-lieu-gia/`

## Phase 1: Test

- [x] T001 [US1] Viết `tests/deploy/test_gh309_prod_khong_doc_du_lieu_gia.py`: mỗi khóa `SOURCE_ENV` là `stat` trong compose.prod, `load_sources` của prod chỉ dựng `StatMarket`, compose.local giữ `fake`. Chạy, ghi RED.

## Phase 2: Code

- [x] T002 [US1] Thêm hai dòng `stat` vào `deploy/compose.prod.yml`. Chạy, ghi GREEN.
- [x] T003 Cập nhật bảng nguồn trong `docs/api/envelope-meta.md`.
- [x] T004 Thêm đợt tdd vào `specs/146`, `specs/166`, `specs/262`, `specs/273`.
- [x] T005 Chạy pytest đầy đủ, ruff, cổng.

- [x] T-230 Cập nhật 2026-11-27 theo #230: thêm nguồn `posting_check` (và các mục cộng thêm) vào các file của issue này; kiểm bằng `tdd.md` mục "Đợt sửa 2026-11-27"

- [x] Đợt #232 (2026-12-06): compose prod thêm khóa Claude và trần lượt tin dán, vẫn `HAIDO_POSTING_READER: model`; xem `specs/232-doc-tin-mo-hinh/tasks.md`.
