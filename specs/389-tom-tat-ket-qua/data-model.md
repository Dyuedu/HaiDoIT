# Data model: Tóm tắt ở đầu kết quả Soi tin (#389)

Không đổi bảng, cột hay revision Alembic. Schema API đổi: `PostingCheckData.summary: PostingSummary | null` (route luôn gắn), kiểu mới `PostingSummary`. Cấu hình: bảng mới `[posting_summary]` trong `config/rules.toml` (`demand_high_percentile = 75`, `demand_low_percentile = 25`). `docs/api/openapi.json` sinh lại.
