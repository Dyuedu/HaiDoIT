# Data model: #391

Postgres (schema `haido`, Alembic): **không đổi**.

BigQuery, project `haido-data`, location `asia-southeast1`:

| Dataset.bảng | Cột | Ghi bởi |
|---|---|---|
| `haido_raw.bronze_postings` | line_no, job_url, ingested_at, payload, source, snapshot_id | `load_snapshot` (xóa rồi chèn theo snapshot) |
| `haido_raw.bronze_listings` | listing_complete, unresolved, error, job_urls ARRAY<STRING>, ingested_at, source, snapshot_id | như trên |
| `haido_silver.posting_clusters` | posting_key, source, job_url, company, title, cluster_id, cluster_size, n_sources | `haido_spark_dedupe` (WRITE_TRUNCATE) |
| `haido_marts.stg_postings`, `stg_listings`, `stg_posting_clusters` | view | dbt |
| `haido_marts.mart_active_postings_daily` | snapshot_date, source, listing_complete, unresolved, active_postings, with_details, day_all_sources | dbt |
| `haido_marts.mart_city_share_daily` | snapshot_date, city, postings, postings_raw, share, day_all_sources | dbt |
| `haido_marts.mart_market_size_daily` | snapshot_date, active_postings, unique_postings, duplicate_share, day_all_sources | dbt |
| `haido_marts.mart_daily_coverage` | snapshot_date, sources_present, sources_complete, all_sources, all_complete, sources | dbt |

GCS: `haido-data-bronze/bronze/{postings,listings}/source=<s>/snapshot_id=<d>/part-<k>.parquet` (layout của #363); `haido-data-artifacts/jobs/<run>/`, `silver/posting_clusters/run=<run>/`; `haido-data-tfstate/haido-data/default.tfstate`.
