# Data model: Kỹ năng còn thiếu thành việc tiếp theo (#387)

Không đổi bảng, cột hay revision Alembic. Schema API đổi: `PostingCheckData.next_steps: list[SkillCode] | null` (route luôn gắn). `docs/api/openapi.json` sinh lại.
