"""Versioned, transport-independent identities shared by batch and future Kafka."""

import hashlib
import json
import re
from datetime import date, datetime
from zoneinfo import ZoneInfo

UTC = ZoneInfo("UTC")

SCHEMA_VERSION = 1
VOLATILE = {"ingested_at", "updated_at", "first_seen_at", "observed_at"}


def canonical(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def token(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,127}", value
    ):
        raise ValueError("Invalid path/identifier token")
    return value


def snapshot_date(value):
    if date.fromisoformat(value).isoformat() != value:
        raise ValueError("Expected YYYY-MM-DD snapshot")
    return value


def posting_id(source, url):
    token(source)
    if not isinstance(url, str) or not url.startswith(("https://", "http://")):
        raise ValueError("Missing or invalid job_url")
    return digest([source, url])


def event(source, snapshot, batch_id, payload, observed_at):
    token(source)
    token(batch_id)
    snapshot_date(snapshot)
    if observed_at.tzinfo is None:
        raise ValueError("observed_at must have a timezone")
    pid = posting_id(source, payload.get("job_url"))
    content_hash = digest({k: v for k, v in payload.items() if k not in VOLATILE})
    return {
        "schema_version": SCHEMA_VERSION,
        "source": source,
        "snapshot_id": snapshot,
        "batch_id": batch_id,
        "posting_id": pid,
        "content_hash": content_hash,
        "event_id": digest([snapshot, batch_id, "posting", pid, content_hash]),
        "observed_at": observed_at.astimezone(UTC).isoformat(),
        "payload": canonical(payload),
    }


def validate_event(row):
    if row.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("Unsupported event schema_version")
    expected = event(
        row["source"],
        row["snapshot_id"],
        row["batch_id"],
        json.loads(row["payload"]),
        datetime.fromisoformat(row["observed_at"]),
    )
    if row != expected:
        raise ValueError("Event identity/payload mismatch")
