"""GCP operations are lazy imports: offline labs do not need ADC or a cloud project."""

import io
import re
from datetime import date

from tools.data_platform.bronze import EVENT_SCHEMA, parquet_bytes, read_batch
from tools.data_platform.contracts import canonical, digest


def qualified_table(name):
    if not re.fullmatch(
        r"[a-z][a-z0-9-]{4,62}\.[A-Za-z_][A-Za-z0-9_]*\.[A-Za-z_][A-Za-z0-9_]*", name
    ):
        raise ValueError("Expected project.dataset.table identifier")
    return f"`{name}`"


def raw_merge_sql(target, stage):
    return (
        f"MERGE {qualified_table(target)} T USING {qualified_table(stage)} S "
        "ON T.event_id = S.event_id WHEN NOT MATCHED THEN INSERT ROW"
    )


def await_job(client, factory, job_id):
    """Recover a committed job when its HTTP response was lost. Retry failed jobs with a new attempt."""
    from google.api_core.exceptions import Conflict

    try:
        job = factory(job_id)
    except Conflict:
        job = client.get_job(job_id)
    return job.result()


def load_raw(store, manifest_key, project, dataset, *, attempt=0, client=None):
    from google.cloud import bigquery

    rows, listing, manifest = read_batch(store, manifest_key)
    target = f"{project}.{dataset}.events"
    qualified_table(target)
    client = client or bigquery.Client(project=project, location="asia-southeast1")
    fingerprint = digest(manifest)
    stage = f"{project}.{dataset}.stage_{fingerprint[:24]}"
    schema = [
        bigquery.SchemaField(
            f.name, "INTEGER" if f.name == "schema_version" else "STRING"
        )
        for f in EVENT_SCHEMA
    ]
    schema += [
        bigquery.SchemaField(k, "STRING") for k in ("bronze_uri", "bronze_generation")
    ]
    schema += [bigquery.SchemaField("snapshot_date", "DATE")]
    table = bigquery.Table(target, schema=schema)
    table.clustering_fields = ["source", "posting_id"]
    table.time_partitioning = bigquery.TimePartitioning(field="snapshot_date")
    client.create_table(table, exists_ok=True)
    posting = next(o for o in manifest["objects"] if o["dataset"] == "postings")
    import pyarrow as pa
    import pyarrow.parquet as pq
    from pyarrow import Table

    stage_schema = (
        EVENT_SCHEMA.append(pa.field("bronze_uri", pa.string()))
        .append(pa.field("bronze_generation", pa.string()))
        .append(pa.field("snapshot_date", pa.date32()))
    )
    data = io.BytesIO()
    pq.write_table(
        Table.from_pylist(
            [
                dict(
                    r,
                    bronze_uri=posting["uri"],
                    bronze_generation=posting["generation"],
                    snapshot_date=date.fromisoformat(r["snapshot_id"]),
                )
                for r in rows
            ],
            schema=stage_schema,
        ),
        data,
    )
    data.seek(0)
    config = bigquery.LoadJobConfig(
        source_format="PARQUET", write_disposition="WRITE_TRUNCATE"
    )
    await_job(
        client,
        lambda job_id: client.load_table_from_file(
            data, stage, job_config=config, job_id=job_id
        ),
        f"haido_load_{fingerprint}_{attempt}",
    )
    query_config = bigquery.QueryJobConfig(maximum_bytes_billed=1_000_000_000)
    await_job(
        client,
        lambda job_id: client.query(
            raw_merge_sql(target, stage), job_config=query_config, job_id=job_id
        ),
        f"haido_merge_{fingerprint}_{attempt}",
    )
    # Source runs are immutable event envelopes too; observations are kept even without detail rows.
    run_id = digest(
        [manifest["source"], manifest["snapshot_id"], manifest["batch_id"], listing]
    )
    run_table = f"{project}.{dataset}.source_runs"
    client.create_table(
        bigquery.Table(
            run_table,
            schema=[
                bigquery.SchemaField(k, "STRING")
                for k in (
                    "event_id",
                    "source",
                    "snapshot_id",
                    "batch_id",
                    "manifest_key",
                    "listing_json",
                )
            ],
        ),
        exists_ok=True,
    )
    params = [
        bigquery.ScalarQueryParameter(k, "STRING", v)
        for k, v in {
            "event_id": run_id,
            "source": manifest["source"],
            "snapshot_id": manifest["snapshot_id"],
            "batch_id": manifest["batch_id"],
            "manifest_key": manifest_key,
            "listing_json": canonical(listing),
        }.items()
    ]
    cols = ", ".join(p.name for p in params)
    sql = (
        f"MERGE {qualified_table(run_table)} T USING (SELECT "
        + ", ".join(f"@{p.name} AS {p.name}" for p in params)
        + f") S ON T.event_id = S.event_id WHEN NOT MATCHED THEN INSERT ({cols}) VALUES ("
        + ", ".join(f"S.{p.name}" for p in params)
        + ")"
    )
    await_job(
        client,
        lambda job_id: client.query(
            sql,
            job_id=job_id,
            job_config=bigquery.QueryJobConfig(
                query_parameters=params, maximum_bytes_billed=1_000_000_000
            ),
        ),
        f"haido_run_{run_id}_{attempt}",
    )
    client.delete_table(stage, not_found_ok=True)
    return {
        "batch_id": manifest["batch_id"],
        "rows": len(rows),
        "manifest_key": manifest_key,
    }


def load_parquet(client, table, rows, schema, batch_key):
    """Replace a run-isolated input table, never truncate shared historical tables."""
    from google.cloud import bigquery

    qualified_table(table)
    config = bigquery.LoadJobConfig(
        source_format="PARQUET", write_disposition="WRITE_TRUNCATE"
    )
    data = io.BytesIO(parquet_bytes(rows, schema))
    return await_job(
        client,
        lambda job_id: client.load_table_from_file(
            data, table, job_config=config, job_id=job_id
        ),
        f"haido_input_{digest([table, batch_key, rows])}",
    )
