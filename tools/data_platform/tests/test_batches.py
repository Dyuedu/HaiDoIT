import json
from datetime import datetime

import pytest

from tools.data_platform.bronze import commit_batch, read_batch
from tools.data_platform.contracts import UTC, event, posting_id
from tools.data_platform.store import LocalStore

NOW = datetime(2026, 12, 8, 0, tzinfo=UTC)


def batch():
    return [
        event(
            "zalo",
            "2026-12-08",
            "run-1",
            {
                "job_url": "https://zalo.example/a",
                "company": "VNG",
                "title": "Python Dev",
                "description": "Python SQL",
            },
            NOW,
        )
    ]


def test_identity_preserves_url_and_day_observations():
    a = batch()[0]
    b = event("zalo", "2026-12-09", "run-2", json.loads(a["payload"]), NOW)
    assert a["posting_id"] == b["posting_id"]
    assert a["event_id"] != b["event_id"]
    same_batch_next_day = event(
        "zalo", "2026-12-09", "run-1", json.loads(a["payload"]), NOW
    )
    assert same_batch_next_day["event_id"] != a["event_id"]
    assert posting_id("zalo", "https://a/?x=1") != posting_id("zalo", "https://a/?x=2")


def test_replay_and_interrupted_upload_are_idempotent(tmp_path):
    store = LocalStore(tmp_path)
    rows = batch()
    listing = {
        "job_urls": ["https://zalo.example/a"],
        "listing_complete": True,
        "unresolved": 0,
    }
    first = commit_batch(store, rows, listing)
    for _ in range(3):
        assert commit_batch(store, rows, listing) == first
        assert read_batch(store, first)[0] == rows
    assert len(list(tmp_path.rglob("postings.parquet"))) == 1


def test_conflicting_retry_fails_without_changing_committed_data(tmp_path):
    store = LocalStore(tmp_path)
    rows = batch()
    uri = commit_batch(
        store, rows, {"job_urls": [], "listing_complete": False, "unresolved": 1}
    )
    changed = [dict(rows[0], payload='{"different": true}')]
    with pytest.raises(ValueError):
        commit_batch(
            store, changed, {"job_urls": [], "listing_complete": False, "unresolved": 1}
        )
    assert read_batch(store, uri)[0] == rows


def test_corruption_and_incomplete_manifest_rejected(tmp_path):
    store = LocalStore(tmp_path)
    uri = commit_batch(
        store, batch(), {"job_urls": [], "listing_complete": False, "unresolved": 0}
    )
    manifest = json.loads(store.get(uri))
    path = tmp_path / manifest["objects"][0]["key"]
    path.write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="checksum|generation"):
        read_batch(store, uri)
    with pytest.raises((ValueError, FileNotFoundError)):
        read_batch(store, "not-committed/manifest.json")


def test_empty_listing_can_be_committed(tmp_path):
    store = LocalStore(tmp_path)
    uri = commit_batch(
        store,
        [],
        {"job_urls": [], "listing_complete": True, "unresolved": 0},
        source="zalo",
        snapshot="2026-12-08",
        batch_id="empty",
    )
    assert read_batch(store, uri)[0] == []


def test_naive_time_bad_source_and_missing_key_rejected():
    for source, url, now in [
        ("zalo", "", NOW),
        ("../escape", "https://a", NOW),
        ("zalo", "https://a", datetime(2026, 12, 8)),
    ]:
        with pytest.raises(ValueError):
            event(source, "2026-12-08", "run-1", {"job_url": url}, now)
