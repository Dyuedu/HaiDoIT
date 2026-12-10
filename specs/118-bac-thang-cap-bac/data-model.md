# Data model: bậc thang cấp bậc (#118)

Không đổi schema. Không bảng mới, không cột mới, không revision Alembic mới (head vẫn `0017_haido_skill_pairs`). API đọc hai bảng có sẵn của snapshot mà `skill-rates` dùng:

| Bảng | Cột đọc | Dùng cho |
|---|---|---|
| `stat_cells` | `n`, `seniority_mix` của ô `(vai trò, nhánh all, cấp all, mọi số năm, vn)` | số tin mỗi cấp, `n_total` |
| `stat_skill_rates` | `seniority`, `skill`, `rate`, `n_scanned` của ô `(vai trò, nhánh all, cấp thô, mọi số năm, vn)` | tỷ lệ ở hai cấp, cỡ mẫu của bước |

Không đổi cấu hình (`rules.toml`), không đổi `REGISTRY.md`. Dữ liệu giả thêm khóa `level_ladder` vào `haido_api/fixtures/fake_market.json`.

## Đợt 2026-12-09 (#191)

AC4 đổi phần "Không đổi schema": `job_posting_facts` thêm `salary_vnd_month` và `salary_version` (revision `0019_haido_fact_salary`, head mới); API đọc thêm `stat_posting_distributions` (`seniority`, `value`, `n` của thước `measure = 'salary'`, ô `(vai trò, nhánh all, cấp thô, mọi số năm, vn)`) cho `levels[].pay`. Cấu hình: bảng `[salary]` mới và `config_version` 2026-12-09.1. Xem `specs/191-luong-theo-cap/data-model.md`.
