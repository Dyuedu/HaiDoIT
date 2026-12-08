"""Run-isolated Spark and dbt execution, used by the CLI and the GitHub Actions runner."""

import json
import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from tools.data_platform.bronze import EVENT_SCHEMA, read_batch
from tools.data_platform.cloud import load_parquet
from tools.data_platform.contracts import digest
from tools.data_platform.datasets import INPUT_SCHEMAS, input_rows
from tools.data_platform.store import GCSStore
from tools.data_platform.warehouse import build_snapshot


def validate_silver(rows, originals):
    actual = {r["event_id"]: r for r in rows}
    expected = {r["event_id"]: r for r in originals}
    if len(actual) != len(rows) or set(actual) != set(expected):
        raise ValueError("Spark row-set mismatch; inspect quarantine before publishing")
    for event_id, row in actual.items():
        if any(
            row.get(key) != expected[event_id].get(key) for key in EVENT_SCHEMA.names
        ):
            raise ValueError(f"Spark changed an immutable event envelope: {event_id}")
    return actual


def spark_batch(
    store,
    manifests,
    *,
    project,
    artifact_bucket,
    service_account,
    subnetwork,
    attempt=0,
):
    import uuid

    from google.api_core.exceptions import AlreadyExists, NotFound
    from google.cloud import dataproc_v1

    verified = [read_batch(store, key) for key in manifests]
    inputs = [
        o["uri"]
        for _, _, manifest in verified
        for o in manifest["objects"]
        if o["dataset"] == "postings"
    ]
    script = Path(__file__).with_name("spark_job.py").read_bytes()
    signature = digest([manifests, [m for _, _, m in verified], script.hex(), attempt])[
        :40
    ]
    batch_id = f"haido-{signature}"
    artifacts = GCSStore(artifact_bucket)
    script_ref = artifacts.put(f"code/{digest(script.hex())}/spark_job.py", script)
    output = f"gs://{artifact_bucket}/silver/{signature}"
    client = dataproc_v1.BatchControllerClient(
        client_options={"api_endpoint": "asia-southeast1-dataproc.googleapis.com:443"}
    )
    parent = f"projects/{project}/locations/asia-southeast1"
    name = f"{parent}/batches/{batch_id}"
    try:
        batch = client.get_batch(name=name)
    except NotFound:
        batch_config = {
            "pyspark_batch": {
                "main_python_file_uri": script_ref["uri"],
                "args": ["--input", *inputs, "--output", output, "--partitions", "4"],
            },
            "runtime_config": {
                "version": "3.0",
                "properties": {
                    "spark.dynamicAllocation.enabled": "false",
                    "spark.executor.instances": "2",
                    "spark.driver.cores": "4",
                    "spark.executor.cores": "4",
                    "spark.eventLog.enabled": "true",
                    "spark.eventLog.dir": f"gs://{artifact_bucket}/spark-events",
                },
            },
            "environment_config": {
                "execution_config": {
                    "service_account": service_account,
                    "subnetwork_uri": subnetwork,
                    "ttl": {"seconds": 1800},
                }
            },
            "labels": {"application": "haido", "purpose": "learning"},
        }
        try:
            client.create_batch(
                parent=parent,
                batch=batch_config,
                batch_id=batch_id,
                request_id=str(uuid.UUID(hex=signature[:32])),
            )
        except AlreadyExists:
            pass
        batch = client.get_batch(name=name)
    # Polling happens in a bounded CI job; the client RPC does not need a multi-hour deadline.
    import time

    deadline = time.monotonic() + 2100
    while batch.state in (
        batch.State.PENDING,
        batch.State.RUNNING,
        batch.State.CANCELLING,
    ):
        if time.monotonic() > deadline:
            raise TimeoutError(f"Spark batch timeout: {name}")
        time.sleep(10)
        batch = client.get_batch(name=name)
    if batch.state != batch.State.SUCCEEDED:
        raise RuntimeError(f"Spark batch failed: {name}; {batch.state_message}")
    # Spark writes all events, not only extraction winners, so observations/skill unions are preserved.
    import pyarrow.parquet as pq
    from pyarrow import fs

    gcs = fs.GcsFileSystem()
    selector = fs.FileSelector(
        f"{artifact_bucket}/silver/{signature}/facts", recursive=True
    )
    rows = []
    for info in gcs.get_file_info(selector):
        if info.path.endswith(".parquet"):
            with gcs.open_input_file(info.path) as stream:
                rows.extend(pq.read_table(stream).to_pylist())
    actual = validate_silver(rows, [r for events, _, _ in verified for r in events])
    return [
        ([actual[r["event_id"]] for r in events], listing, manifest)
        for events, listing, manifest in verified
    ]


def run_dbt(snapshot, *, target="bigquery", env=None):
    project = Path(__file__).with_name("dbt")
    environment = dict(
        os.environ,
        DBT_PROFILES_DIR=str(project),
        DBT_SEND_ANONYMOUS_USAGE_STATS="false",
    )
    environment.update(env or {})
    args = [
        sys.executable,
        "-m",
        "dbt.cli.main",
        "--project-dir",
        str(project),
        "--target",
        target,
        "--vars",
        json.dumps({"snapshot_id": snapshot}),
    ]
    for command in ("build", "docs generate"):
        subprocess.run(
            [args[0], args[1], args[2], *command.split(), *args[3:]],
            env=environment,
            check=True,
            timeout=1200,
        )


def cloud_warehouse(history, snapshot, *, project, run_id, baseline=None):
    from google.cloud import bigquery

    bundle = build_snapshot(history, snapshot, baseline=baseline)
    signature = digest([run_id, bundle])[:24]
    inputs, marts = f"haido_input_{signature}", f"haido_mart_{signature}"
    client = bigquery.Client(project=project, location="asia-southeast1")
    for name in (inputs, marts):
        dataset = bigquery.Dataset(f"{project}.{name}")
        dataset.location = "asia-southeast1"
        dataset.default_table_expiration_ms = int(
            timedelta(days=7).total_seconds() * 1000
        )
        client.create_dataset(dataset, exists_ok=True)
    for name, rows in input_rows(bundle).items():
        load_parquet(
            client, f"{project}.{inputs}.{name}", rows, INPUT_SCHEMAS[name], signature
        )
    run_dbt(
        snapshot,
        env={
            "GOOGLE_CLOUD_PROJECT": project,
            "HAIDO_INPUT_DATASET": inputs,
            "HAIDO_MART_DATASET": marts,
        },
    )
    for name in (
        "stat_cells",
        "stat_city_shares",
        "stat_sources",
        "stat_job_lifecycle",
        "stat_skill_rates",
    ):
        rows = list(client.list_rows(f"{project}.{marts}.{name}"))
        bundle["tables"][name] = [dict(r) for r in rows]
    return bundle, {
        "input_dataset": inputs,
        "mart_dataset": marts,
        "validated_at": datetime.now(UTC).isoformat(),
    }
