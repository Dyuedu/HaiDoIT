# Data model: #348

## Lược đồ DB: không đổi

Không migration Alembic, không đổi bảng hay cột. Head Alembic giữ nguyên.

## `haido_core/vocab/skills_seed.json`

| Khóa | Trước | Sau |
|---|---|---|
| `version` | `seed-2026-11-23` | `seed-2026-12-10` |
| `skills[]` | 265 mã | 273 mã (thêm `maven`, `juniper`, `wordpress`, `testrail`, `notion`, `sharepoint`, `power_apps`, `wireframing`; `source` `gh-348: thẻ của site, snapshot 2026-12-10`) |
| `skills[].aliases` | | thêm 56 cách viết thành bí danh của mã có sẵn (trừ `balsamiq`, `axure` vào mã mới `wireframing`) và 6 bí danh của `leadership` (#340) |
| `scan_skip` | 58 từ | 68 từ (thêm 10 từ của quyết định, kể cả `lanh dao`) |

## `haido_core/vocab/skills_excluded.json`

| Khóa | Trước | Sau |
|---|---|---|
| `version` | `excluded-2026-11-23` | `excluded-2026-12-10` |
| `snapshot` | `2026-11-20` | `2026-12-10` (snapshot bằng chứng mới nhất; số tin của 158 dòng đầu vẫn từ 2026-11-20, đã ghi trong `note`) |
| `entries[]` | 158 dòng | 420 dòng (262 dòng mới, số tin của snapshot 2026-12-10) |

## `web/tests/fixtures`

`skills.json` sinh lại (273 mã, `vocab_version`); `posting-read-*.json` chỉ đổi `vocab_version`.

`config/classify.toml`: không đổi (`classify_version` giữ nguyên).
