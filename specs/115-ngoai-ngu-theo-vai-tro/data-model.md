# Data model: ngoại ngữ (#115)

## Migration `0012_haido_language_shares` (nối `0011_haido_work_model`, head duy nhất)

### `haido.job_posting_facts`

| Cột | Kiểu | Ghi chú |
|---|---|---|
| **languages** | JSONB, null | **mới**. Danh sách `[["english","required"],["japanese","plus"]]`; chỉ mã ngôn ngữ và mức, không văn bản JD (AD-11). NULL ở hàng cũ và ở tin không có văn bản (chưa đọc) |

### `haido.stat_language_shares` (bảng mới)

| Cột | Kiểu | Ghi chú |
|---|---|---|
| snapshot_id | FK `snapshots`, khóa chính | |
| role | text, khóa chính | |
| language | text, khóa chính | `english`, `japanese` |
| n_required, n_plus, n_scanned | integer | CHECK: không âm, `n_required + n_plus <= n_scanned` |
| config_version | text | phiên bản luật khi đếm |

Chỉ ô entry toàn quốc. `n_absent = n_scanned - n_required - n_plus` (không lưu). `replace_stats` xóa rồi ghi bảng này trong cùng giao dịch với các bảng `stat_*` khác và kiểm `n_scanned` không vượt `n` của ô entry.

Hạ cấp bỏ bảng rồi bỏ cột.

## Phiên bản dữ kiện

`FactVersion.languages` thuộc so sánh `version()` của `ingest`. `classify_version` đổi (`classify-2026-12-07.1`) nên đêm đầu có một hàng dữ kiện mới cho mỗi tin trong cửa sổ 60 ngày (một lần). `aggregate` chỉ đọc `languages` từ dữ kiện có `classify_version` bằng bản hiện hành; dữ kiện cũ không vào `n_scanned`.

## Config

`config/classify.toml`: `classify_version` thành `classify-2026-12-07.1`, mục `[languages]` mới. `config/rules.toml`: `config_version` thành `2026-12-07.1` (AD-10). Bảy fixture `web/tests/fixtures/posting-check-*.json` sinh lại `config_version`.

## Đợt 2026-12-09 (#191)

`haido.job_posting_facts` thêm hai cột `salary_vnd_month` (integer, NULL được) và `salary_version` (text, NULL được), revision `0019_haido_fact_salary`. Không đổi bảng hay cột nào khác của issue này. Xem `specs/191-luong-theo-cap/data-model.md`.
