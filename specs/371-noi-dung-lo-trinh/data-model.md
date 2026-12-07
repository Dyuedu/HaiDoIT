# Data model

Không đổi bảng, cột hay revision Alembic. Chỉ đổi `haido_api/content/learning_path.json`: bỏ khóa `review` của mỗi vai trò (còn `skills`, `topics`) và viết lại `_note`. Hình response `/api/v1/learning-path` không đổi.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Không đổi bảng, cột hay revision Alembic. Đổi hình JSON: nội dung `learning_path.json` thêm `resource_domains` và `resources` (thay `resource`); response `learning-path` có `resources[]` với `kind`, `cost`, và `not_on_path`. Xem `docs/api/envelope-meta.md`, `docs/api/openapi.json`.

## Đợt 2026-12-07 (sửa theo review của #121)

Không đổi bảng, cột hay revision Alembic. Nội dung `learning_path.json`: `resource_domains` đổi các mục dùng chung (`github.io`, `js.org`, `herokuapp.com`, `go.jp`, `or.jp`) thành tên miền cụ thể, bỏ mục không URL nào dùng; chủ đề `backend` thêm "ORM và truy cập dữ liệu" (không `choose_one`). Response `learning-path` không đổi hình; ràng buộc mới: URL tài liệu qua luật chung.
