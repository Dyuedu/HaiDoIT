# Data model: Tóm tắt ở đầu kết quả Soi tin (#389)

Không đổi bảng, cột hay revision Alembic. Schema API đổi: `PostingCheckData.summary: PostingSummary | null` (route luôn gắn), kiểu mới `PostingSummary`. Cấu hình: bảng mới `[posting_summary]` trong `config/rules.toml` (`demand_high_percentile = 75`, `demand_low_percentile = 25`). `docs/api/openapi.json` sinh lại.

## Đợt 2026-12-09 (#191)

`haido.job_posting_facts` thêm hai cột `salary_vnd_month` (integer, NULL được) và `salary_version` (text, NULL được), revision `0019_haido_fact_salary`. Không đổi bảng hay cột nào khác của issue này. Xem `specs/191-luong-theo-cap/data-model.md`.
