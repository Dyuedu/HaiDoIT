"""Phần dùng chung của các DAG Hải Đồ: nạp Parquet bronze của một snapshot vào BigQuery."""
from __future__ import annotations

PROJECT = "haido-data"
BUCKET = "haido-data-bronze"
RAW = "haido_raw"
DATASETS = ("postings", "listings")
BRONZE_CMD = (
    "python bronze.py --snapshot {snapshot} "
    "--redacted /opt/haido/data/redacted --seen /opt/haido/data/seen"
)


def notify_failure(context) -> None:
    """on_failure_callback: gửi một dòng tới HAIDO_ALERT_WEBHOOK (Discord hoặc Slack) nếu có."""
    import json
    import os
    import urllib.request

    ti = context.get("task_instance")
    text = f"Hải Đồ Airflow: {ti.dag_id}.{ti.task_id} lỗi (run {ti.run_id}, lần {ti.try_number})"
    print(text)
    url = os.environ.get("HAIDO_ALERT_WEBHOOK")
    if not url:
        return
    body = json.dumps({"content": text, "text": text}).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=10)
    except Exception as exc:  # báo lỗi không được làm hỏng thêm task
        print(f"không gửi được cảnh báo: {exc}")


def load_snapshot(snapshot: str) -> dict:
    """Parquet của snapshot -> bảng raw. Xóa rồi chèn lại phần của snapshot trong một transaction,
    nên chạy lại bao nhiêu lần cũng ra cùng kết quả."""
    from google.cloud import bigquery, storage

    gcs = storage.Client(project=PROJECT)
    bq = bigquery.Client(project=PROJECT, location="asia-southeast1")
    out = {}
    for ds in DATASETS:
        uris = [
            f"gs://{BUCKET}/{b.name}"
            for b in gcs.list_blobs(BUCKET, prefix=f"bronze/{ds}/")
            if f"/snapshot_id={snapshot}/" in b.name and b.name.endswith(".parquet")
        ]
        if not uris:
            out[ds] = 0
            continue
        stage = f"{PROJECT}.{RAW}._load_{ds}_{snapshot.replace('-', '')}"
        hive = bigquery.HivePartitioningOptions()
        hive.mode = "STRINGS"
        hive.source_uri_prefix = f"gs://{BUCKET}/bronze/{ds}/"
        cfg = bigquery.LoadJobConfig(
            source_format=bigquery.SourceFormat.PARQUET,
            write_disposition="WRITE_TRUNCATE",
            hive_partitioning=hive,
            parquet_options=bigquery.ParquetOptions.from_api_repr({"enableListInference": True}),
        )
        bq.load_table_from_uri(uris, stage, job_config=cfg).result()
        target = f"{PROJECT}.{RAW}.bronze_{ds}"
        bq.query(
            f"""
            CREATE TABLE IF NOT EXISTS `{target}` LIKE `{stage}`;
            BEGIN TRANSACTION;
            DELETE FROM `{target}` WHERE snapshot_id = @snap;
            INSERT INTO `{target}` SELECT * FROM `{stage}`;
            COMMIT TRANSACTION;
            """,
            job_config=bigquery.QueryJobConfig(
                query_parameters=[bigquery.ScalarQueryParameter("snap", "STRING", snapshot)]
            ),
        ).result()
        bq.delete_table(stage, not_found_ok=True)
        out[ds] = bq.get_table(target).num_rows
    return out
