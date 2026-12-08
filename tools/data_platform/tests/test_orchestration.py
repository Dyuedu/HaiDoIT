"""#382 hướng 1: VPS 4 GB chỉ capture/export; GitHub Actions điều phối phần cloud."""

import json
import sys
import types
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
import yaml

from tools.data_platform.bronze import commit_batch
from tools.data_platform.contracts import UTC, event
from tools.data_platform.store import LocalStore

REPO = Path(__file__).resolve().parents[3]
PIPELINE = REPO / ".github/workflows/data-platform-pipeline.yml"
CHECKS = REPO / ".github/workflows/data-platform.yml"
TODAY = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date().isoformat()


def fake_crawler(rows_by_call):
    """Crawler giả ghi nối thêm (giống crawlers/base.write_jsonl) vào thư mục được mount."""
    calls = []

    def run(command, check, timeout):
        mount = next(a for a in command if a.startswith("type=bind,source="))
        data = Path(mount.split("source=")[1].split(",")[0])
        snapshot = next(a for a in command if a.startswith("HAIDO_SNAPSHOT="))
        raw = data / "raw" / "zalo.jsonl"
        raw.parent.mkdir(parents=True, exist_ok=True)
        rows = rows_by_call[len(calls)]
        with raw.open("a", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row) + "\n")
        seen = data / "seen" / snapshot.split("=")[1] / "zalo.json"
        seen.parent.mkdir(parents=True, exist_ok=True)
        seen.write_text(
            json.dumps(
                {
                    "job_urls": [r["job_url"] for r in rows],
                    "listing_complete": True,
                    "unresolved": 0,
                    "error": None,
                }
            ),
            encoding="utf-8",
        )
        calls.append(command)
        return types.SimpleNamespace(returncode=0)

    return run


def test_capture_freezes_only_this_batch_even_when_crawler_appends(
    tmp_path, monkeypatch
):
    from tools.data_platform import capture

    monkeypatch.setitem(
        sys.modules,
        "fcntl",
        types.SimpleNamespace(LOCK_EX=2, flock=lambda fd, op: None),
    )
    monkeypatch.setenv("HAIDO_DAILY_LOCK", str(tmp_path / "daily.lock"))
    old = {"job_url": "https://zalo.example/old", "title": "Old"}
    new = {"job_url": "https://zalo.example/new", "title": "New"}
    monkeypatch.setattr(capture.subprocess, "run", fake_crawler([[old], [new]]))
    kwargs = {
        "root": tmp_path / "cap",
        "image": "scraper:sha-1",
        "browser_image": "b:sha-1",
    }
    capture.capture_source("zalo", TODAY, "run-a", **kwargs)
    second = capture.capture_source("zalo", TODAY, "run-b", **kwargs)
    frozen = json.loads(Path(second).read_text(encoding="utf-8"))
    urls = [json.loads(e["payload"])["job_url"] for e in frozen["events"]]
    assert urls == [new["job_url"]]


def test_snapshot_manifests_lists_only_committed_batches_of_that_day(tmp_path):
    from tools.data_platform.cli import snapshot_manifests

    store = LocalStore(tmp_path)
    keys = {}
    for day in ("2026-12-07", "2026-12-08"):
        row = event(
            "zalo",
            day,
            "run-1",
            {"job_url": "https://zalo.example/a", "title": "A"},
            datetime(2026, 12, 8, tzinfo=UTC),
        )
        keys[day] = commit_batch(
            store,
            [row],
            {"listing_complete": True, "unresolved": 0, "error": None, "job_urls": []},
        )
    # Object không có manifest (upload dở) không được tính.
    store.put(
        "bronze/source=zalo/snapshot_id=2026-12-08/batch_id=run-2/postings.parquet",
        b"x",
    )
    assert snapshot_manifests(store, "2026-12-08") == [keys["2026-12-08"]]


def test_runner_retries_with_fresh_attempt_numbers_then_succeeds():
    from tools.data_platform.runner import run_with_retries

    attempts = []

    def flaky(action, payload):
        attempts.append(payload["attempt"])
        if len(attempts) < 3:
            raise RuntimeError("transient")
        return {"ok": action}

    result = run_with_retries(
        "load", {"x": 1}, execute=flaky, retries=2, run_attempt=2, sleep=lambda s: None
    )
    assert result == {"ok": "load"}
    assert len(set(attempts)) == 3
    assert min(attempts) > 1  # khác dải attempt của lần chạy lại thứ nhất


def test_runner_gives_up_after_retries():
    from tools.data_platform.runner import run_with_retries

    def broken(action, payload):
        raise RuntimeError("down")

    with pytest.raises(RuntimeError, match="down"):
        run_with_retries(
            "build", {}, execute=broken, retries=1, run_attempt=1, sleep=lambda s: None
        )


def test_dates_default_to_today_and_replay_is_bounded():
    from tools.data_platform.runner import plan_dates

    assert plan_dates("", "", today="2026-12-08") == ["2026-12-08"]
    assert plan_dates("2026-12-01", "2026-12-03", today="2026-12-08") == [
        "2026-12-01",
        "2026-12-02",
        "2026-12-03",
    ]
    with pytest.raises(ValueError):
        plan_dates("2026-01-01", "2026-12-08", today="2026-12-08")  # quá 31 ngày
    with pytest.raises(ValueError):
        plan_dates("2026-12-09", "2026-12-09", today="2026-12-08")  # ngày tương lai


def test_evidence_is_read_from_file_or_gcs(tmp_path):
    from tools.data_platform.worker import read_evidence

    path = tmp_path / "cost.json"
    path.write_text('{"pilot_days": 3}', encoding="utf-8")
    assert read_evidence(str(path)) == {"pilot_days": 3}

    seen = {}

    class Fake:
        def __init__(self, bucket):
            seen["bucket"] = bucket

        def get(self, key):
            seen["key"] = key
            return b'{"pilot_days": 4}'

    assert read_evidence("gs://haido-art/evidence/cost.json", store=Fake) == {
        "pilot_days": 4
    }
    assert seen == {"bucket": "haido-art", "key": "evidence/cost.json"}


def test_pipeline_workflow_orchestrates_cloud_steps_without_airflow():
    flow = yaml.safe_load(PIPELINE.read_text(encoding="utf-8"))
    triggers = flow.get("on", flow.get(True))
    assert "schedule" in triggers
    assert set(triggers["workflow_dispatch"]["inputs"]) >= {"start", "end"}
    assert flow["permissions"] == {"contents": "read", "id-token": "write"}
    assert flow["concurrency"]["cancel-in-progress"] is False
    jobs = flow["jobs"]
    assert {"plan", "load", "build", "publish", "replay"} <= set(jobs)

    def needs(job):
        value = jobs[job].get("needs", [])
        return {value} if isinstance(value, str) else set(value)

    assert "plan" in needs("load")
    assert "load" in needs("build")
    assert "build" in needs("publish")
    assert jobs["replay"]["strategy"]["max-parallel"] == 1
    text = PIPELINE.read_text(encoding="utf-8")
    assert "google-github-actions/auth@" in text
    assert "workload_identity_provider" in text
    assert "credentials_json" not in text
    # Lịch chỉ chạy khi pilot chi phí đã bật cờ.
    assert "HAIDO_SCHEDULE_ENABLED" in text


def test_airflow_is_removed_and_ci_paths_exist():
    assert not (REPO / "tools/data_platform/airflow").exists()
    assert not (REPO / "tools/data_platform/tests/airflow_container.py").exists()
    checks = yaml.safe_load(CHECKS.read_text(encoding="utf-8"))
    assert "airflow" not in checks["jobs"]
    for job in checks["jobs"].values():
        for step in job.get("steps", []):
            run = step.get("run", "")
            if run.startswith("ruff "):
                assert (REPO / run.split()[-1]).is_dir(), run
    assert (
        "airflow"
        not in (REPO / "tools/data_platform/requirements.txt")
        .read_text(encoding="utf-8")
        .lower()
    )


def test_vps_capture_script_only_captures_and_exports():
    script = (REPO / "tools/data_platform/vps/capture.sh").read_text(encoding="utf-8")
    assert script.startswith("#!/usr/bin/env bash")
    assert "set -euo pipefail" in script
    assert "worker capture" in script and "worker export" in script
    for later_step in ("worker load", "worker build", "worker publish"):
        assert later_step not in script


def test_history_until_uses_paths_not_downloads(tmp_path):
    from tools.data_platform.cli import manifests_until

    store = LocalStore(tmp_path)
    for day in ("2026-12-06", "2026-12-08", "2026-12-09"):
        row = event(
            "zalo",
            day,
            "run-1",
            {"job_url": "https://zalo.example/a", "title": "A"},
            datetime(2026, 12, 8, tzinfo=UTC),
        )
        commit_batch(
            store,
            [row],
            {"listing_complete": True, "unresolved": 0, "error": None, "job_urls": []},
        )
    keys = manifests_until(store, "2026-12-08")
    assert [k.split("snapshot_id=")[1][:10] for k in keys] == [
        "2026-12-06",
        "2026-12-08",
    ]


def test_spark_is_opt_in_for_daily_builds(tmp_path):
    from tools.data_platform.worker import silver_history

    store = LocalStore(tmp_path)
    row = event(
        "zalo",
        "2026-12-08",
        "run-1",
        {"job_url": "https://zalo.example/a", "title": "A"},
        datetime(2026, 12, 8, tzinfo=UTC),
    )
    key = commit_batch(
        store,
        [row],
        {"listing_complete": True, "unresolved": 0, "error": None, "job_urls": []},
    )

    def spark(store, keys):
        raise AssertionError("Spark must not run unless enabled")

    history = silver_history(store, [key], use_spark=False, spark=spark)
    assert [r["event_id"] for r in history[0][0]] == [row["event_id"]]
    assert (
        silver_history(store, [key], use_spark=True, spark=lambda s, k: "spark")
        == "spark"
    )
