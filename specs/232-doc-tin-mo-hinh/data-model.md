# Data Model: Đọc tin dán bằng model

Không đổi. Không bảng, cột hay revision Alembic nào thay đổi; tin dán không được lưu (AD-11). Bộ đếm lượt nằm trong RAM của tiến trình. Hình `PostingReadData` và `PostingReadResponse` giữ nguyên (`specs/230-hinh-soi-tin/`). Chỉ đổi cấu hình: bảng `[posting_read]` và `extract_config_version` trong `config/extract.toml`.
