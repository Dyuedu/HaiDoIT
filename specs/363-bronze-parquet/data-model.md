# Data model: Bronze Parquet

Không đổi bảng, cột hay revision Alembic của Postgres. Thêm hai dataset trong bucket `haido-lake` (#362).

## `bronze/postings/source=<nguồn>/snapshot_id=<YYYY-MM-DD>/part-<k>.parquet`

Grain: một dòng của `data/redacted/<nguồn>.jsonl`.

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `line_no` | int64 | Vị trí dòng trong file redacted của lượt ghi, từ 0. Từ #384 không còn là khóa: khóa logic là `source` + SHA-256 của `payload` |
| `job_url` | string, null được | `job_url` của dòng, để lọc mà không phải parse `payload` |
| `ingested_at` | timestamp[us, UTC] | Lúc ghi lên lake, không phải lúc crawler lấy về |
| `payload` | string | Nguyên dòng JSON sau redact |
| `source`, `snapshot_id` | từ đường dẫn | Hive partition |

Partition của lượt đầu tiên chứa mọi dòng redacted có từ trước, không chỉ dòng của ngày đó.

## `bronze/listings/source=<nguồn>/snapshot_id=<YYYY-MM-DD>/part-<k>.parquet`

Grain: một seen file tại lúc chạy bronze. Part có `k` lớn nhất là bản mới nhất của ngày.

| Cột | Kiểu |
|---|---|
| `listing_complete` | bool |
| `unresolved` | int64 |
| `error` | string, null được |
| `job_urls` | list<string> |
| `ingested_at` | timestamp[us, UTC] |
