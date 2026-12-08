"""Parse the production adapter graph offline inside the locked worker image."""

import json
from pathlib import Path

from dbt.cli.main import dbtRunner

project = "/app/tools/data_platform/dbt"
result = dbtRunner().invoke(
    [
        "parse",
        "--project-dir",
        project,
        "--profiles-dir",
        project,
        "--target",
        "bigquery",
        "--vars",
        json.dumps({"snapshot_id": "2026-12-08"}),
    ]
)
assert result.success, result.exception
manifest = json.loads((Path(project) / "target/manifest.json").read_text())
model = manifest["nodes"]["model.haido_platform.stat_skill_rates"]
assert model["config"]["materialized"] == "incremental"
assert len(model["config"]["unique_key"]) == 7
print("BigQuery adapter graph parsed; full-grain incremental MERGE configured")
