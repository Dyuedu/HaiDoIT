# Data model

Không đổi bảng, cột hay revision Alembic. Chỉ đổi `haido_api/content/learning_path.json`: bỏ khóa `review` của mỗi vai trò (còn `skills`, `topics`) và viết lại `_note`. Hình response `/api/v1/learning-path` không đổi.
