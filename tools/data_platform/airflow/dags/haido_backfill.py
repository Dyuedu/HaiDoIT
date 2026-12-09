"""Nạp lại các ngày cũ từ data/seen: bronze từng ngày -> load từng ngày (mapped) -> dbt một lần.

Không chờ log daily.sh (log chỉ giữ 30 ngày). Postings đã có trên lake thì bronze bỏ qua
(so hash), nên ngày cũ chủ yếu thêm listings: danh sách tin đang hiển thị của ngày đó.
Trigger với start/end (YYYY-MM-DD); trống thì lấy mọi ngày có trong seen/.
"""
from __future__ import annotations

from pathlib import Path

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, Param, task

from haido_lib import BRONZE_CMD, BUCKET, load_snapshot, notify_failure

with DAG(
    dag_id="haido_backfill",
    schedule=None,
    start_date=pendulum.datetime(2026, 12, 1, tz="Asia/Ho_Chi_Minh"),
    catchup=False,
    max_active_runs=1,
    params={
        "start": Param(None, type=["null", "string"], description="YYYY-MM-DD"),
        "end": Param(None, type=["null", "string"], description="YYYY-MM-DD"),
    },
    default_args={"on_failure_callback": notify_failure},
    tags=["haido", "backfill"],
) as dag:

    @task
    def snapshots(params=None) -> list[str]:
        days = sorted(p.name for p in Path("/opt/haido/data/seen").iterdir() if p.is_dir())
        lo, hi = (params or {}).get("start"), (params or {}).get("end")
        return [d for d in days if (not lo or d >= lo) and (not hi or d <= hi)]

    days = snapshots()

    @task
    def bronze_all(days: list[str]) -> list[str]:
        """Tuần tự từng ngày, cũ trước: postings mới của ngày nào ghi vào đúng ngày đó."""
        import os
        import subprocess

        env = {**os.environ, "HAIDO_LAKE_ENDPOINT": f"gs://{BUCKET}"}
        for d in days:
            out = subprocess.run(
                BRONZE_CMD.format(snapshot=d), shell=True, cwd="/opt/haido/scraper",
                env=env, capture_output=True, text=True,
            )
            print(f"== {d}\n{out.stdout}{out.stderr}")
            out.check_returncode()
        return days

    @task(retries=2)
    def load_one(snapshot: str) -> dict:
        return load_snapshot(snapshot)

    loaded = load_one.expand(snapshot=bronze_all(days))

    dbt_build = BashOperator(
        task_id="dbt_build",
        cwd="/opt/haido/dbt",
        bash_command=(
            "/opt/dbt/bin/dbt build --profiles-dir . --project-dir . "
            "--target-path /tmp/dbt-target --log-path /tmp/dbt-logs"
        ),
    )

    loaded >> dbt_build
