# Research #382

Ngày 2026-12-08, đọc repo public và resolve HEAD bằng GitHub API:

- https://github.com/GoogleCloudPlatform/python-docs-samples/tree/bbc70567fbffbd4f4cf3f0388ccbaeaa377e995b/bigquery : lấy pattern load job + job.result; không append mù khi retry.
- https://github.com/dbt-labs/jaffle-shop/tree/5beb145b00f5465ec759cfcdd9745e858818cf95 : lấy phân lớp staging/intermediate/marts và schema tests; không sao chép domain thương mại.
- https://github.com/apache/spark/tree/50fbad2b2273819bfd1cda5104116b21e8381071/examples/src/main/python/sql/streaming : tham khảo DataFrame/checkpoint; streaming chỉ là ADR đợt này.

Tài liệu chính thức: BigQuery Parquet load, dbt BigQuery incremental merge, Spark Structured Streaming, Airflow prerequisites. GCS/BQ cùng region. Không tuyên bố exactly-once cho toàn pipeline.

## Bổ sung 2026-12-08 — điều phối không dùng Airflow

VPS đo được 2 vCPU / 3,8 GB, lúc crawl còn khoảng 950 MB trống: Airflow 3 (api-server, scheduler, dag-processor, metadata DB) không vừa.

- https://github.com/google-github-actions/auth/tree/7c6bc770dae815cd3e89ee6cdf493a5fab2cc093 : lấy cách đăng nhập GCP bằng Workload Identity Federation (`id-token: write`, `workload_identity_provider`, `service_account`), không cần file key trên runner. Không dùng `credentials_json`.
- https://github.com/simonw/ca-fires-history/tree/9484240c79b02e1bf9b494c27201131e55166833 : mẫu dùng GitHub Actions `schedule` + `workflow_dispatch` làm bộ lập lịch batch nhỏ. Lấy ý tưởng lịch; không lấy cách commit dữ liệu vào git.

Không lấy: Cloud Composer (khoảng vài trăm USD/tháng, vượt mục tiêu $50), Dagster/Prefect tự host (vẫn cần process thường trú trên VPS). Giới hạn đã biết: `schedule` của GitHub có thể trễ vài phút tới hàng chục phút; chấp nhận vì snapshot theo ngày.
