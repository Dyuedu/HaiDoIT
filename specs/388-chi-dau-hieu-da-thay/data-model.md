# Data model: Chỉ dấu hiệu đã tìm thấy đứng đầu (#388)

Không đổi bảng, cột hay revision Alembic. Không đổi schema API.

## Đợt 2026-12-09 (#191)

`haido.job_posting_facts` thêm hai cột `salary_vnd_month` (integer, NULL được) và `salary_version` (text, NULL được), revision `0019_haido_fact_salary`. Không đổi bảng hay cột nào khác của issue này. Xem `specs/191-luong-theo-cap/data-model.md`.
