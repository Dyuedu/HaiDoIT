# Data Model: #119 (#200–#202)

Không đổi bảng, cột hay revision Alembic.

Trình duyệt: thêm khóa `haido:cv-gaps` = `{"v": 1, "decisions": {"<mã kỹ năng>": "know" | "learn" | "skip"}}`, tối đa 200 mã, chỉ mã đúng định dạng. Không chứa gì của CV. "Xóa dữ liệu" xóa theo tiền tố `haido:`.
