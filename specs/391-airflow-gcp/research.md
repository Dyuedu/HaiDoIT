# Research: #391

| Nguồn | Lấy gì | Không lấy gì, vì sao |
|---|---|---|
| [apache/airflow `docker-compose.yaml` @ f3b4fec](https://github.com/apache/airflow/blob/f3b4fec993aa879e013819d3d07e499dd0b4cf7d/airflow-core/docs/howto/docker-compose/docker-compose.yaml) | Tách `api-server`, `scheduler`, `dag-processor`; `AIRFLOW__CORE__EXECUTION_API_SERVER_URL` trỏ api-server; `user: "${AIRFLOW_UID}:0"` để đọc file của user host | CeleryExecutor + Redis + worker + triggerer: thêm khoảng 1 GB RAM, VPS không có; dùng LocalExecutor, `parallelism=1`. `_PIP_ADDITIONAL_REQUIREMENTS`: file gốc tự cảnh báo chỉ dùng thử; cài vào image |
| [GoogleCloudPlatform/dataproc-templates @ 416711c](https://github.com/GoogleCloudPlatform/dataproc-templates/tree/416711ca860f4904a93e708dab1dba1ccb68ca07/python) | Mẫu GCS → BigQuery chạy bằng `batches submit pyspark`, job đọc thẳng `gs://` | Ghi BigQuery bằng spark-bigquery connector cần bucket tạm và jar; ở đây Spark ghi Parquet vào bucket artifacts, Airflow nạp bằng load job như bronze |
| [ChuquEmeka/Airflow-dbt-bigquery-gcs-healthcare-data-pipeline](https://github.com/ChuquEmeka/Airflow-dbt-bigquery-gcs-healthcare-data-pipeline) (tham khảo cấu trúc, không ghim commit vì không lấy code) | Thứ tự GCS → BigQuery raw → dbt staging/marts | Dùng provider `apache-airflow-providers-google`; ở đây gọi thư viện `google-cloud-*` trong task để dag-processor parse nhẹ (đo RAM trên VPS) |
| Nhánh lưu trữ `feat/382-cloud-data-platform` (commit 0813ff5, #382) | `terraform/main.tf` (bucket, dataset, SA, mạng Spark, budget) | Toàn bộ worker, warehouse, workflow GitHub Actions của #382: điều phối nay do Airflow, không dùng |
| `haido_core/domain/cluster.py` (#100) | `identity_key` làm khóa cụm cho Spark | Không viết luật gộp mới |

Số đo tự làm trên VPS (09/12/2026): Airflow 3.4.0 rảnh khoảng 680–760 MB, chạy task khoảng 940 MB; dbt build đỉnh 662 MB ở scheduler.
