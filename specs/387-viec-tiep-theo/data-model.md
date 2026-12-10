# Data model: Kỹ năng còn thiếu thành việc tiếp theo (#387)

Không đổi bảng, cột hay revision Alembic. Schema API đổi: `PostingCheckData.next_steps: list[SkillCode] | null` (route luôn gắn). `docs/api/openapi.json` sinh lại.

## Đợt 2026-12-09 (#191)

`haido.job_posting_facts` thêm hai cột `salary_vnd_month` (integer, NULL được) và `salary_version` (text, NULL được), revision `0019_haido_fact_salary`. Không đổi bảng hay cột nào khác của issue này. Xem `specs/191-luong-theo-cap/data-model.md`.
