"""Atomic, opt-in publisher. Existing haido tables and API shapes are preserved."""

import json
from datetime import date

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert

from tools.data_platform.contracts import canonical, digest, snapshot_date

REQUIRED = {
    "job_postings",
    "pipeline_runs",
    "job_observations",
    "job_posting_facts",
    "stat_job_lifecycle",
    "stat_cells",
    "stat_city_shares",
    "stat_skill_rates",
    "stat_sources",
}
RECEIPTS_SQL = """
CREATE SCHEMA IF NOT EXISTS data_platform;
CREATE TABLE IF NOT EXISTS data_platform.publications (
    snapshot_id date PRIMARY KEY, checksum text NOT NULL,
    published_at timestamptz NOT NULL DEFAULT now()
);
"""


def bundle_checksum(bundle):
    # Database queries and partitioned Spark output do not guarantee row order.
    return digest(
        {
            k: v
            for k, v in bundle.items()
            if k not in ("tables", "inputs", "lineage", "cluster_members")
        }
        | {
            "tables": {
                name: sorted(rows, key=canonical)
                for name, rows in bundle["tables"].items()
            }
        }
    )


def validate_bundle(bundle):
    snapshot_date(bundle["snapshot_id"])
    if bundle.get("schema_version") != 1 or bundle["status"] not in (
        "published",
        "partial",
    ):
        raise ValueError("Unsupported bundle/status")
    if set(bundle["tables"]) != REQUIRED:
        raise ValueError("Incomplete serving bundle")
    for name, rows in bundle["tables"].items():
        if any(
            r.get("snapshot_id", bundle["snapshot_id"]) != bundle["snapshot_id"]
            for r in rows
        ):
            raise ValueError(f"Foreign snapshot in {name}")
    if not bundle["tables"]["stat_cells"]:
        raise ValueError("No cell registry")
    cell_keys = ("role", "branch", "seniority", "years", "scope")
    cells = {tuple(r[k] for k in cell_keys): r for r in bundle["tables"]["stat_cells"]}
    if len(cells) != len(bundle["tables"]["stat_cells"]):
        raise ValueError("Duplicate cells")
    seen = set()
    for row in bundle["tables"]["stat_skill_rates"]:
        key = tuple(row[k] for k in cell_keys)
        pk = (*key, row["skill"])
        if pk in seen or key not in cells:
            raise ValueError("Duplicate/orphan skill row")
        seen.add(pk)
        if not 0 <= row["n_with"] <= row["n_scanned"] <= cells[key]["n"]:
            raise ValueError("Invalid skill population")
        expected = row["n_with"] / row["n_scanned"] if row["n_scanned"] else 0.0
        if abs(row["rate"] - expected) > 1e-9:
            raise ValueError("Invalid skill rate")


def initialize_serving(engine):
    with engine.begin() as conn:
        conn.exec_driver_sql(RECEIPTS_SQL)


def publish_bundle(engine, bundle, *, validated=False, fail_before_close=False):
    from haido_core.db import tables

    validate_bundle(bundle)
    if not validated:
        raise ValueError("dbt/parity validation must succeed before publish")
    day = date.fromisoformat(bundle["snapshot_id"])
    fingerprint = bundle_checksum(bundle)
    with engine.begin() as conn:
        conn.execute(
            sa.text("SELECT pg_advisory_xact_lock(hashtext(:key))"),
            {"key": f"haido-snapshot:{day}"},
        )
        previous = conn.execute(
            sa.text(
                "SELECT checksum FROM data_platform.publications WHERE snapshot_id=:day"
            ),
            {"day": day},
        ).scalar()
        if previous:
            if previous != fingerprint:
                raise ValueError("Closed snapshot checksum conflict")
            current = conn.execute(
                sa.select(tables.snapshots.c.status).where(
                    tables.snapshots.c.snapshot_id == day
                )
            ).scalar()
            if current not in ("published", "partial"):
                raise ValueError(
                    "Publication receipt exists but closed snapshot is missing; verify database restore"
                )
            return "unchanged"
        conn.execute(
            insert(tables.snapshots).values(snapshot_id=day).on_conflict_do_nothing()
        )
        status = conn.execute(
            sa.select(tables.snapshots.c.status)
            .where(tables.snapshots.c.snapshot_id == day)
            .with_for_update()
        ).scalar_one()
        if status != "open":
            raise ValueError("Snapshot already closed by another publisher")
        # Do not mix a candidate with an existing partially written legacy snapshot.
        for name in ("pipeline_runs", "job_posting_facts", "stat_cells"):
            table = getattr(tables, name)
            if conn.execute(
                sa.select(sa.func.count())
                .select_from(table)
                .where(table.c.snapshot_id == day)
            ).scalar():
                raise ValueError(
                    "Snapshot contains legacy writes; use a new snapshot or an isolated candidate DB"
                )
        posting_map = {}
        for row in bundle["tables"]["job_postings"]:
            values = {k: row[k] for k in ("source", "source_url")}
            conn.execute(
                insert(tables.job_postings).values(**values).on_conflict_do_nothing()
            )
            posting_map[row["id"]] = conn.execute(
                sa.select(tables.job_postings.c.id).where(
                    tables.job_postings.c.source == row["source"],
                    tables.job_postings.c.source_url == row["source_url"],
                )
            ).scalar_one()
        run_map = {}
        for row in bundle["tables"]["pipeline_runs"]:
            run_map[row["source"]] = conn.execute(
                insert(tables.pipeline_runs)
                .values(**dict(row, snapshot_id=day))
                .returning(tables.pipeline_runs.c.id)
            ).scalar_one()
        for name in (
            "job_posting_facts",
            "job_observations",
            "stat_job_lifecycle",
            "stat_cells",
            "stat_city_shares",
            "stat_sources",
            "stat_skill_rates",
        ):
            table = getattr(tables, name)
            prepared = []
            for row in bundle["tables"][name]:
                value = dict(row)
                if "posting_id" in value:
                    value["posting_id"] = posting_map[value["posting_id"]]
                if name == "job_observations":
                    value["pipeline_run_id"] = run_map[value.pop("source")]
                if name == "stat_cells" and isinstance(value["seniority_mix"], str):
                    value["seniority_mix"] = json.loads(value["seniority_mix"])
                for column in table.c:
                    if isinstance(column.type, sa.Date) and isinstance(
                        value.get(column.name), str
                    ):
                        value[column.name] = date.fromisoformat(value[column.name])
                prepared.append(value)
            if prepared:
                conn.execute(insert(table), prepared)
        if fail_before_close:
            raise RuntimeError("injected failure before snapshot close")
        conn.execute(
            tables.snapshots.update()
            .where(tables.snapshots.c.snapshot_id == day)
            .values(
                status=bundle["status"],
                sources_failed=bundle["sources_failed"],
                theta_version=bundle["theta_version"],
                closed_at=sa.func.now(),
            )
        )
        conn.execute(
            sa.text(
                "INSERT INTO data_platform.publications (snapshot_id, checksum) VALUES (:day, :checksum)"
            ),
            {"day": day, "checksum": fingerprint},
        )
    return "published"
