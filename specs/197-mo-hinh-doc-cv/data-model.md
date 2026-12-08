# Dữ liệu

Phản hồi có thêm cv_gaps. Nhánh stream gửi stage, result hoặc error; không thay bảng PostgreSQL.


## Đợt 2026-12-08

Không đổi bảng PostgreSQL. `ExtractTrace` trong response `POST /api/v1/advisor/roadmap` thêm `vocab_version` (mặc định `seed_version()`), `input_tokens`, `output_tokens` (mặc định `null`).
