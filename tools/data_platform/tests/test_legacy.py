from tools.data_platform.tests.test_batches import batch
from tools.data_platform.warehouse import build_snapshot


def test_legacy_observations_extend_lifecycle_without_inventing_old_jd():
    pid = batch()[0]["posting_id"]
    baseline = {
        "schema_version": 1,
        "cutoff": "2026-12-07",
        "tables": {
            "job_postings": [
                {"id": pid, "source": "zalo", "source_url": "https://zalo.example/a"}
            ],
            "pipeline_runs": [
                {"snapshot_id": "2026-12-07", "source": "zalo", "success": True}
            ],
            "job_observations": [
                {"snapshot_id": "2026-12-07", "posting_id": pid, "source": "zalo"}
            ],
            "job_posting_facts": [],
        },
    }
    listing = {"job_urls": ["https://zalo.example/a"], "listing_complete": True}
    manifest = {"source": "zalo", "snapshot_id": "2026-12-08", "batch_id": "run-1"}
    result = build_snapshot(
        [(batch(), listing, manifest)], "2026-12-08", baseline=baseline
    )
    life = result["tables"]["stat_job_lifecycle"][0]
    assert life["times_seen"] == 2
    assert life["first_seen"] == "2026-12-07"


def test_stale_outside_window_representative_uses_legacy_reclassification_rule():
    from dataclasses import replace
    from datetime import datetime

    from haido_core.config import load_rules
    from tools.data_platform.contracts import UTC, event

    rules = replace(load_rules(), window_days=1)
    payload = {
        "job_url": "https://zalo.example/a",
        "company": "VNG",
        "title": "Backend Developer",
        "description": "Requirements: Python SQL",
        "job_level": "Junior",
    }
    old_event = event(
        "zalo", "2026-12-07", "old", payload, datetime(2026, 12, 7, tzinfo=UTC)
    )
    old = build_snapshot(
        [
            (
                [old_event],
                {"job_urls": [payload["job_url"]], "listing_complete": True},
                {"source": "zalo", "snapshot_id": "2026-12-07", "batch_id": "old"},
            )
        ],
        "2026-12-07",
        rules=rules,
    )
    baseline = {"schema_version": 1, "cutoff": "2026-12-07", "tables": old["tables"]}
    baseline["tables"]["job_posting_facts"][0]["classify_version"] = "stale"
    baseline["tables"]["job_posting_facts"][0]["role"] = "obsolete-role"
    payload = dict(payload, job_url="https://zalo.example/b")
    new_event = event(
        "zalo", "2026-12-08", "new", payload, datetime(2026, 12, 8, tzinfo=UTC)
    )
    result = build_snapshot(
        [
            (
                [new_event],
                {"job_urls": [payload["job_url"]], "listing_complete": True},
                {"source": "zalo", "snapshot_id": "2026-12-08", "batch_id": "new"},
            )
        ],
        "2026-12-08",
        rules=rules,
        baseline=baseline,
    )
    assert (
        max(
            row["n"]
            for row in result["tables"]["stat_cells"]
            if row["role"] == "backend"
        )
        == 1
    )
