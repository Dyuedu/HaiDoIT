from datetime import date

from tools.data_platform.tests.test_batches import batch
from tools.data_platform.warehouse import build_snapshot


def test_frozen_bronze_builds_dense_mart_inputs_and_never_reads_future():
    rows = batch()
    listing = {
        "job_urls": ["https://zalo.example/a"],
        "listing_complete": True,
        "unresolved": 0,
        "error": None,
    }
    manifest = {"source": "zalo", "snapshot_id": "2026-12-08", "batch_id": "run-1"}
    bundle = build_snapshot([(rows, listing, manifest)], "2026-12-08")
    assert bundle["snapshot_id"] == "2026-12-08"
    assert bundle["status"] == "partial"  # other automatic sources have not run
    assert bundle["tables"]["stat_cells"]
    assert bundle["tables"]["stat_skill_rates"]
    assert bundle["tables"]["job_observations"][0]["snapshot_id"] == "2026-12-08"
    assert all(r["snapshot_id"] == "2026-12-08" for r in bundle["tables"]["stat_cells"])
    assert (
        build_snapshot(
            [(rows, listing, dict(manifest, snapshot_id="2026-12-09"))], "2026-12-08"
        )["tables"]["job_observations"]
        == []
    )


def test_failed_listing_does_not_make_a_job_absent():
    rows = batch()
    history = [
        (
            rows,
            {"job_urls": ["https://zalo.example/a"], "listing_complete": True},
            {"source": "zalo", "snapshot_id": "2026-12-08", "batch_id": "a"},
        )
    ]
    for day in [9, 10, 11]:
        history.append(
            (
                [],
                {"job_urls": [], "listing_complete": False, "error": "offline"},
                {
                    "source": "zalo",
                    "snapshot_id": f"2026-12-{day}",
                    "batch_id": f"b{day}",
                },
            )
        )
    result = build_snapshot(history, date(2026, 12, 11).isoformat())
    assert result["tables"]["stat_job_lifecycle"][0]["absent"] is False
