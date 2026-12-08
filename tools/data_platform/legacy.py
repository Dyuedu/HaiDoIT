"""Read-only legacy bootstrap. Never invent historical descriptions from current jobs."""

from datetime import date, datetime

import sqlalchemy as sa

from tools.data_platform.contracts import posting_id, snapshot_date


def json_value(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: json_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_value(v) for v in value]
    return value


def export_baseline(engine, cutoff):
    from haido_core.db import tables

    day = date.fromisoformat(snapshot_date(cutoff))
    result = {}
    with engine.connect().execution_options(isolation_level="REPEATABLE READ") as conn:  # noqa: SIM117 - separate connection and explicit read-only transaction
        with conn.begin():
            conn.exec_driver_sql("SET TRANSACTION READ ONLY")
            status = conn.execute(
                sa.select(tables.snapshots.c.status).where(
                    tables.snapshots.c.snapshot_id == day
                )
            ).scalar()
            if status not in ("published", "partial"):
                raise ValueError("Bootstrap cutoff must be an existing closed snapshot")
            for name in ("pipeline_runs", "job_observations", "job_posting_facts"):
                table = getattr(tables, name)
                result[name] = [
                    json_value(dict(row))
                    for row in conn.execute(
                        sa.select(table).where(table.c.snapshot_id <= day)
                    ).mappings()
                ]
            ids = {
                r["posting_id"]
                for name in ("job_observations", "job_posting_facts")
                for r in result[name]
            }
            result["job_postings"] = [
                dict(row)
                for row in conn.execute(
                    sa.select(tables.job_postings).where(
                        tables.job_postings.c.id.in_(ids)
                    )
                ).mappings()
            ]
    by_id = {r["id"]: r for r in result["job_postings"]}
    mapping = {
        pid: posting_id(r["source"], r["source_url"]) for pid, r in by_id.items()
    }
    for row in result["job_postings"]:
        row["id"] = mapping[row["id"]]
    for name in ("job_observations", "job_posting_facts"):
        for row in result[name]:
            original_id = row["posting_id"]
            row["source"] = by_id[original_id]["source"]
            row["posting_id"] = mapping[original_id]
            row.pop("pipeline_run_id", None)
    for row in result["pipeline_runs"]:
        row.pop("id", None)
    return {
        "schema_version": 1,
        "cutoff": cutoff,
        "provenance": "legacy-haido-read-only-export",
        "tables": result,
    }
