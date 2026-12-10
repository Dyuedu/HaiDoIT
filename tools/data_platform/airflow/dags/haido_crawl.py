"""Lượt đêm trên Airflow (#400): crawl từng nguồn, redact, ingest, kho, nhịp hai, rồi ghi "xong".

Mỗi task gọi `/opt/haidoit/deploy/daily.sh step ...` (cùng file với cron cũ) qua docker của host,
nên lệnh crawl, image và giới hạn RAM vẫn ở `deploy/compose.scraper.yml`. Dòng "xong" cuối log
ngày là tín hiệu `haido_daily` chờ để đưa bronze lên GCS.

Dự phòng: cài `deploy/crontab.daily-sh.txt` và pause DAG này. Guard bỏ qua cả lượt nếu daily.sh
đang chạy hoặc snapshot đã xong, nên bật lại Airflow sau daily.sh không crawl lần hai.
Thử đường ống ban ngày: trigger với {"snapshot": "2099-01-01", "dry_run": true}.
"""
from __future__ import annotations

from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, Param, task
from airflow.task.trigger_rule import TriggerRule

from haido_lib import notify_failure

VN = "Asia/Ho_Chi_Minh"
DAILY = "/opt/haidoit/deploy/daily.sh"
SNAP = "{{ ti.xcom_pull(task_ids='snapshot') }}"
# Thứ tự như daily.sh: nguồn API trước, nguồn cần trình duyệt sau.
SOURCES = ["zalo", "itnavi", "careerlink", "vietnamworks", "topdev", "momo", "itviec", "topcv"]


def step(task_id: str, args: str, **kw) -> BashOperator:
    return BashOperator(
        task_id=task_id,
        bash_command=f"bash {DAILY} step {args}",
        env={
            "HAIDO_SNAPSHOT": SNAP,
            "HAIDO_NIGHTLY_DRY_RUN": "{{ '1' if params.dry_run else '0' }}",
        },
        append_env=True,
        **kw,
    )


with DAG(
    dag_id="haido_crawl",
    schedule="0 2 * * *",
    start_date=pendulum.datetime(2026, 12, 1, tz=VN),
    catchup=False,
    max_active_runs=1,
    is_paused_upon_creation=True,
    dagrun_timeout=timedelta(hours=12),
    params={
        "snapshot": Param(None, type=["null", "string"], description="YYYY-MM-DD; trống = ngày của lượt chạy"),
        "dry_run": Param(False, type="boolean", description="chỉ chạy `true` trong từng image, không crawl"),
    },
    default_args={"retries": 0, "on_failure_callback": notify_failure},
    tags=["haido", "crawl"],
) as dag:

    @task
    def snapshot(params=None, dag_run=None) -> str:
        if params and params.get("snapshot"):
            return params["snapshot"]
        return pendulum.instance(dag_run.run_after).in_timezone(VN).strftime("%Y-%m-%d")

    snap = snapshot()
    guard = step("guard", "guard", skip_on_exit_code=99)

    # Một nguồn một task, mỗi task thử lại một lần. Parallelism 1 nên chạy lần lượt theo
    # priority_weight; nguồn nào hỏng cũng không chặn nguồn sau.
    crawls = [
        step(
            f"crawl_{source}",
            f"crawl {source}",
            retries=1,
            retry_delay=timedelta(minutes=5),
            execution_timeout=timedelta(hours=7),
            priority_weight=len(SOURCES) - i,
            weight_rule="absolute",
        )
        for i, source in enumerate(SOURCES)
    ]

    # none_skipped: chạy khi mọi nguồn đã xong (kể cả hỏng), bỏ qua khi guard bỏ qua.
    redact_ingest = step("redact_ingest", "redact-ingest", trigger_rule=TriggerRule.NONE_SKIPPED)
    warehouse = step("warehouse", "warehouse")
    beat_two = step("beat_two", "beat-two", trigger_rule=TriggerRule.NONE_SKIPPED)
    backup = step("backup", "backup", trigger_rule=TriggerRule.NONE_SKIPPED)
    done = step("done", "done", trigger_rule=TriggerRule.NONE_SKIPPED)

    snap >> guard >> crawls >> redact_ingest >> warehouse >> beat_two >> backup >> done
