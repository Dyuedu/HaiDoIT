"""Gộp tin trùng chéo nguồn bằng PySpark trên Dataproc Serverless, mỗi Chủ nhật (hoặc chạy tay).

VPS chỉ gửi job qua REST API và chờ: Spark chạy trên GCP, không tốn RAM VPS.
upload job -> submit batch -> chờ xong -> nạp haido_silver.posting_clusters -> dbt build.
Ngân sách: 1 driver + 2 executor x 4 vCPU, tắt dynamic allocation, TTL 30 phút.
"""
from __future__ import annotations

import time

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, task

from haido_lib import PROJECT, notify_failure

REGION = "asia-southeast1"
ARTIFACTS = "haido-data-artifacts"
BRONZE_POSTINGS = "gs://haido-data-bronze/bronze/postings"
SPARK_SA = f"haido-spark@{PROJECT}.iam.gserviceaccount.com"
SUBNET = f"projects/{PROJECT}/regions/{REGION}/subnetworks/haido-spark"

with DAG(
    dag_id="haido_spark_dedupe",
    schedule="0 5 * * 0",
    start_date=pendulum.datetime(2026, 12, 1, tz="Asia/Ho_Chi_Minh"),
    catchup=False,
    max_active_runs=1,
    default_args={"on_failure_callback": notify_failure},
    tags=["haido", "spark", "dataproc"],
) as dag:

    @task
    def upload_job() -> dict:
        from google.cloud import storage

        run = pendulum.now("UTC").strftime("%Y%m%d-%H%M%S")
        bucket = storage.Client(project=PROJECT).bucket(ARTIFACTS)
        uris = {}
        for name in ("dedupe.py", "cluster.py"):
            blob = bucket.blob(f"jobs/{run}/{name}")
            blob.upload_from_filename(f"/opt/haido/spark/{name}")
            uris[name] = f"gs://{ARTIFACTS}/{blob.name}"
        return {"run": run, **uris, "output": f"gs://{ARTIFACTS}/silver/posting_clusters/run={run}"}

    @task(retries=0)
    def submit_and_wait(job: dict) -> dict:
        import google.auth
        from google.auth.transport.requests import AuthorizedSession

        creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
        http = AuthorizedSession(creds)
        base = f"https://dataproc.googleapis.com/v1/projects/{PROJECT}/locations/{REGION}/batches"
        batch_id = f"dedupe-{job['run']}"
        body = {
            "pysparkBatch": {
                "mainPythonFileUri": job["dedupe.py"],
                "pythonFileUris": [job["cluster.py"]],
                "args": ["--postings", BRONZE_POSTINGS, "--output", job["output"]],
            },
            "runtimeConfig": {
                "version": "2.2",
                "properties": {
                    "spark.dynamicAllocation.enabled": "false",
                    "spark.executor.instances": "2",
                    "spark.driver.cores": "4",
                    "spark.executor.cores": "4",
                },
            },
            "environmentConfig": {
                "executionConfig": {
                    "serviceAccount": SPARK_SA,
                    "subnetworkUri": SUBNET,
                    "stagingBucket": ARTIFACTS,
                    "ttl": "1800s",
                }
            },
            "labels": {"app": "haido", "job": "dedupe"},
        }
        r = http.post(base, params={"batchId": batch_id}, json=body)
        r.raise_for_status()
        print("submitted", batch_id)
        deadline = time.time() + 40 * 60
        while time.time() < deadline:
            b = http.get(f"{base}/{batch_id}").json()
            state = b.get("state")
            print(pendulum.now("UTC").to_time_string(), state)
            if state == "SUCCEEDED":
                usage = b.get("runtimeInfo", {}).get("approximateUsage", {})
                print("usage", usage)
                return {**job, "batch": batch_id, "usage": usage}
            if state in ("FAILED", "CANCELLED"):
                raise RuntimeError(f"{batch_id} {state}: {b.get('stateMessage')}")
            time.sleep(30)
        raise TimeoutError(batch_id)

    @task
    def load_clusters(job: dict) -> int:
        from google.cloud import bigquery

        bq = bigquery.Client(project=PROJECT, location=REGION)
        ds = bigquery.Dataset(f"{PROJECT}.haido_silver")
        ds.location = REGION
        bq.create_dataset(ds, exists_ok=True)
        cfg = bigquery.LoadJobConfig(source_format=bigquery.SourceFormat.PARQUET, write_disposition="WRITE_TRUNCATE")
        table = f"{PROJECT}.haido_silver.posting_clusters"
        bq.load_table_from_uri(f"{job['output']}/*.parquet", table, job_config=cfg).result()
        return bq.get_table(table).num_rows

    dbt_build = BashOperator(
        task_id="dbt_build",
        cwd="/opt/haido/dbt",
        bash_command=(
            "/opt/dbt/bin/dbt build --profiles-dir . --project-dir . "
            "--target-path /tmp/dbt-target --log-path /tmp/dbt-logs"
        ),
    )

    load_clusters(submit_and_wait(upload_job())) >> dbt_build
