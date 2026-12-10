"""Sau lượt crawl của daily.sh: bronze lên GCS -> BigQuery raw -> dbt build.

daily.sh vẫn là nơi duy nhất crawl và redact. Airflow tắt trong lúc crawl (VPS 4 GB),
bật lại sau, chạy lượt 02:00 bị lỡ (catchup=False vẫn chạy lượt gần nhất).
Chạy tay cho một ngày khác: trigger với param snapshot=YYYY-MM-DD.
"""
from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.standard.sensors.python import PythonSensor
from airflow.sdk import DAG, Param, task

from haido_lib import BRONZE_CMD, BUCKET, load_snapshot, notify_failure

VN = "Asia/Ho_Chi_Minh"
SNAP = "{{ ti.xcom_pull(task_ids='snapshot') }}"


def _daily_done(snapshot: str) -> bool:
    log = Path(f"/opt/haido/logs/daily-{snapshot}.log")
    return log.exists() and "xong" in log.read_text(encoding="utf-8", errors="replace").splitlines()[-1]


with DAG(
    dag_id="haido_daily",
    schedule="0 2 * * *",
    start_date=pendulum.datetime(2026, 12, 1, tz=VN),
    catchup=False,
    max_active_runs=1,
    params={"snapshot": Param(None, type=["null", "string"], description="YYYY-MM-DD; trống = ngày của lượt chạy")},
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5), "on_failure_callback": notify_failure},
    tags=["haido", "bronze", "bigquery", "dbt"],
) as dag:

    @task
    def snapshot(params=None, dag_run=None) -> str:
        if params and params.get("snapshot"):
            return params["snapshot"]
        return pendulum.instance(dag_run.run_after).in_timezone(VN).strftime("%Y-%m-%d")

    snap = snapshot()

    wait_daily = PythonSensor(
        task_id="wait_daily",
        python_callable=_daily_done,
        op_kwargs={"snapshot": SNAP},
        mode="reschedule",
        poke_interval=300,
        timeout=6 * 3600,
    )

    bronze = BashOperator(
        task_id="bronze_to_gcs",
        cwd="/opt/haido/scraper",
        env={"HAIDO_LAKE_ENDPOINT": f"gs://{BUCKET}"},
        append_env=True,
        bash_command=BRONZE_CMD.format(snapshot=SNAP),
    )

    @task
    def load_raw(snapshot: str) -> dict:
        return load_snapshot(snapshot)

    loaded = load_raw(snap)

    dbt_build = BashOperator(
        task_id="dbt_build",
        cwd="/opt/haido/dbt",
        bash_command=(
            "/opt/dbt/bin/dbt build --profiles-dir . --project-dir . "
            "--target-path /tmp/dbt-target --log-path /tmp/dbt-logs"
        ),
    )

    snap >> wait_daily >> bronze >> loaded >> dbt_build
