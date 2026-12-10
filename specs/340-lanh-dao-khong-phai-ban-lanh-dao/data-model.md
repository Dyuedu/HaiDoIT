# Data model: #340

## Lược đồ DB: không đổi

Không migration Alembic, không đổi bảng hay cột.

## `haido_core/vocab/skills_seed.json`

| Khóa | Trước | Sau |
|---|---|---|
| `version` | `seed-2026-11-23` | `seed-2026-12-10` (cùng đợt với #348) |
| `scan_skip` | 58 từ | thêm `lanh dao` (cùng 9 từ của #348) |
| mã `leadership`, `aliases` | 7 | thêm `tu duy lanh dao`, `kinh nghiem lanh dao`, `vai tro lanh dao`, `lanh dao nhom`, `lanh dao doi`, `dan dat nhom` |

`job_posting_facts.skills` (mã kỹ năng → số lượt) đổi nội dung khi `ingest` quét lại; không đổi cột.
