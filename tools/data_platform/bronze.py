"""Commit data first, manifest last. Readers reject uncommitted or corrupt batches."""

import io
import json
from datetime import datetime

import pyarrow as pa
import pyarrow.parquet as pq

from tools.data_platform.contracts import (
    UTC,
    canonical,
    snapshot_date,
    token,
    validate_event,
)
from tools.data_platform.store import checksum

EVENT_SCHEMA = pa.schema(
    [
        ("schema_version", pa.int64()),
        *[
            (key, pa.string())
            for key in (
                "source",
                "snapshot_id",
                "batch_id",
                "posting_id",
                "content_hash",
                "event_id",
                "observed_at",
                "payload",
            )
        ],
    ]
)
LISTING_SCHEMA = pa.schema(
    [
        ("listing_complete", pa.bool_()),
        ("unresolved", pa.int64()),
        ("error", pa.string()),
        ("job_urls", pa.list_(pa.string())),
    ]
)


def parquet_bytes(rows, schema):
    out = io.BytesIO()
    pq.write_table(pa.Table.from_pylist(rows, schema=schema), out, compression="snappy")
    return out.getvalue()


def commit_batch(
    store, rows, listing, *, source=None, snapshot=None, batch_id=None, captured_at=None
):
    rows = sorted(rows, key=lambda row: row["event_id"])
    if rows:
        source, snapshot, batch_id = (
            rows[0][key] for key in ("source", "snapshot_id", "batch_id")
        )
    token(source)
    token(batch_id)
    snapshot_date(snapshot)
    for row in rows:
        validate_event(row)
        if (row["source"], row["snapshot_id"], row["batch_id"]) != (
            source,
            snapshot,
            batch_id,
        ):
            raise ValueError("Mixed source/snapshot/batch")
    if len({r["event_id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate event_id within batch")
    if not isinstance(listing.get("listing_complete"), bool) or not isinstance(
        listing.get("job_urls"), list
    ):
        raise ValueError("Missing listing completion/observations")  # noqa: TRY004 - public contract validation
    if not isinstance(listing.get("unresolved"), int) or listing["unresolved"] < 0:
        raise ValueError("Invalid unresolved count")
    normalized_listing = {
        k: listing.get(k)
        for k in ("listing_complete", "unresolved", "error", "job_urls")
    }
    normalized_listing["job_urls"] = sorted(set(normalized_listing["job_urls"]))
    prefix = f"bronze/source={source}/snapshot_id={snapshot}/batch_id={batch_id}"
    objects = []
    for name, records, schema in [
        ("postings", rows, EVENT_SCHEMA),
        ("listings", [normalized_listing], LISTING_SCHEMA),
    ]:
        obj = store.put(f"{prefix}/{name}.parquet", parquet_bytes(records, schema))
        objects.append(dict(obj, dataset=name, rows=len(records)))
    manifest = {
        "schema_version": 1,
        "status": "complete",
        "source": source,
        "captured_at": captured_at
        or max((r["observed_at"] for r in rows), default=f"{snapshot}T00:00:00+00:00"),
        "snapshot_id": snapshot,
        "batch_id": batch_id,
        "objects": objects,
    }
    captured = datetime.fromisoformat(manifest["captured_at"])
    if captured.tzinfo is None:
        raise ValueError("captured_at must have timezone")
    manifest["captured_at"] = captured.astimezone(UTC).isoformat()
    key = f"{prefix}/manifest.json"
    store.put(key, canonical(manifest).encode())
    return key


def read_batch(store, manifest_key):
    manifest = json.loads(store.get(manifest_key))
    if manifest.get("status") != "complete" or manifest.get("schema_version") != 1:
        raise ValueError("Incomplete/unsupported manifest")
    if len(manifest["objects"]) != 2 or {o["dataset"] for o in manifest["objects"]} != {
        "postings",
        "listings",
    }:
        raise ValueError("Manifest must contain postings and listings")
    datasets = {}
    for obj in manifest["objects"]:
        data = store.get(obj["key"], obj["generation"])
        if checksum(data) != obj["checksum"]:
            raise ValueError("Object checksum mismatch")
        records = pq.read_table(io.BytesIO(data)).to_pylist()
        if len(records) != obj["rows"]:
            raise ValueError("Manifest row count mismatch")
        datasets[obj["dataset"]] = records
    for row in datasets["postings"]:
        validate_event(row)
        if any(row[k] != manifest[k] for k in ("source", "snapshot_id", "batch_id")):
            raise ValueError("Manifest/event mismatch")
    if len(datasets["listings"]) != 1:
        raise ValueError("Expected one listing record")
    return datasets["postings"], datasets["listings"][0], manifest
