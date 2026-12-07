# Data model

Không đổi bảng, cột hay migration. `haido_api/content/learning_path.json`: mỗi vai trò thêm `review` (`null`, hoặc `{"reviewed_on": "YYYY-MM-DD", "record": "docs/..."}`). Hình response không đổi.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Không đổi bảng, cột hay revision Alembic. Đổi hình JSON: nội dung `learning_path.json` thêm `resource_domains` và `resources` (thay `resource`); response `learning-path` có `resources[]` với `kind`, `cost`, và `not_on_path`. Xem `docs/api/envelope-meta.md`, `docs/api/openapi.json`.
