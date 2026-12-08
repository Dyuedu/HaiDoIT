# Data model: #326

Không đổi bảng, cột hay revision Alembic. Chỉ thêm hai trường vào response `GET /api/v1/market-overview`:

- `data.experience_open: boolean | null`
- `data.city_lead: { more, less, roles_leaning_more[≤3], roles_leaning_less[≤3] } | null`
