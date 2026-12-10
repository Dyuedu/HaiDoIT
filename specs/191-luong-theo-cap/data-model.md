# Data model: Lương đăng tuyển theo cấp (#191)

Một revision Alembic mới: `0019_haido_fact_salary` (nối tiếp `0018_haido_posting_distributions`, head duy nhất).

| Bảng | Cột | Kiểu | Ghi chú |
|---|---|---|---|
| `haido.job_posting_facts` | `salary_vnd_month` | INTEGER, NULL được | Lương đăng tuyển đã giải, VND một tháng gross. NULL: tin không ghi lương dạng số dùng được, hoặc hàng cũ chưa giải. Không chứa chữ lương (AD-11). |
| `haido.job_posting_facts` | `salary_version` | TEXT, NULL được | Phiên bản bộ giải (`[salary].parser_version`) đã giải số trên. NULL ở hàng cũ; NULL hay khác bản hiện hành thì `ingest` giải lại (như `vocab_version`). |

Hạ cấp bỏ hai cột. Bảng vẫn chỉ-thêm (trigger chặn UPDATE/DELETE); hàng cũ không bị sửa, `ingest` thêm phiên bản mới.

Không đổi: `stat_posting_distributions` (CHECK của 0018 đã cho phép `measure = 'salary'`), `stat_cells`, mọi bảng khác. API đổi hình (`levels[].pay`, `meta.cells[cấp].n_by_measure.salary`); `docs/api/openapi.json` sinh lại. Cấu hình: bảng `[salary]` mới ở `config/rules.toml`.
