"""Execute the real dbt graph against DuckDB on frozen domain-produced inputs."""

import os
import subprocess
import sys
from pathlib import Path

import duckdb

from tools.data_platform.local_lab import prepare_duckdb
from tools.data_platform.tests.test_batches import batch
from tools.data_platform.warehouse import build_snapshot


def test_dbt_build_matches_reference_and_rejects_corruption(tmp_path):
    rows = batch()
    bundle = build_snapshot(
        [
            (
                rows,
                {"job_urls": ["https://zalo.example/a"], "listing_complete": True},
                {"source": "zalo", "snapshot_id": "2026-12-08", "batch_id": "run-1"},
            )
        ],
        "2026-12-08",
    )
    database = tmp_path / "lab.duckdb"
    prepare_duckdb(bundle, database)
    project = Path(__file__).resolve().parents[1] / "dbt"
    env = dict(
        os.environ,
        HAIDO_DUCKDB_PATH=str(database),
        DBT_PROFILES_DIR=str(project),
        DBT_SEND_ANONYMOUS_USAGE_STATS="false",
        DBT_TARGET_PATH=str(tmp_path / "target"),
        DBT_LOG_PATH=str(tmp_path / "logs"),
    )
    args = [
        sys.executable,
        "-m",
        "dbt.cli.main",
        "build",
        "--project-dir",
        str(project),
        "--target",
        "local",
        "--vars",
        '{snapshot_id: "2026-12-08"}',
    ]
    result = subprocess.run(
        args, env=env, capture_output=True, text=True, timeout=120, check=False
    )
    assert result.returncode == 0, result.stdout + result.stderr
    with duckdb.connect(str(database)) as conn:
        assert (
            conn.execute("select count(*) from marts.stat_skill_rates").fetchone()[0]
            > 0
        )
        conn.execute("update raw.expected_skill_rates set n_with = n_with + 1")
    bad = subprocess.run(
        args, env=env, capture_output=True, text=True, timeout=120, check=False
    )
    assert bad.returncode != 0, "The independent reference parity gate must fail"
