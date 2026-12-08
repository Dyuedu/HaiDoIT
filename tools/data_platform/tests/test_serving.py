import copy
import os

import pytest
import sqlalchemy as sa

from tools.data_platform.serving import publish_bundle, validate_bundle
from tools.data_platform.tests.test_batches import batch
from tools.data_platform.warehouse import build_snapshot


def fixture_bundle():
    return build_snapshot(
        [
            (
                batch(),
                {"job_urls": ["https://zalo.example/a"], "listing_complete": True},
                {"source": "zalo", "snapshot_id": "2026-12-08", "batch_id": "run-1"},
            )
        ],
        "2026-12-08",
    )


def test_serving_validation_rejects_partial_bundle_or_foreign_snapshot():
    bundle = fixture_bundle()
    validate_bundle(bundle)
    del bundle["tables"]["stat_cells"]
    with pytest.raises(ValueError):
        validate_bundle(bundle)
    bundle = fixture_bundle()
    bundle["tables"]["stat_cells"][0]["snapshot_id"] = "2026-12-09"
    with pytest.raises(ValueError):
        validate_bundle(bundle)


def test_atomic_publisher_replay_and_rollback():
    url = os.environ.get("HAIDO_PLATFORM_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Requires a migrated, isolated PostgreSQL database ending _test")
    if not sa.engine.make_url(url).database.endswith("_test"):
        pytest.fail("Refusing non-test database")
    engine = sa.create_engine(url)
    bundle = fixture_bundle()
    assert publish_bundle(engine, bundle, validated=True) == "published"
    assert publish_bundle(engine, bundle, validated=True) == "unchanged"
    from tools.data_platform.legacy import export_baseline

    baseline = export_baseline(engine, "2026-12-08")
    assert baseline["provenance"] == "legacy-haido-read-only-export"
    assert baseline["tables"]["job_observations"]
    assert all("description" not in r for r in baseline["tables"]["job_posting_facts"])
    changed = copy.deepcopy(bundle)
    changed["tables"]["stat_cells"][0]["n"] += 1
    with pytest.raises(ValueError):
        publish_bundle(engine, changed, validated=True)
    failed = copy.deepcopy(bundle)
    failed["snapshot_id"] = "2026-12-09"
    for rows in failed["tables"].values():
        for row in rows:
            if "snapshot_id" in row:
                row["snapshot_id"] = "2026-12-09"
    with pytest.raises(RuntimeError, match="injected"):
        publish_bundle(engine, failed, validated=True, fail_before_close=True)
    with engine.connect() as conn:
        assert (
            conn.execute(
                sa.text(
                    "select count(*) from haido.snapshots where snapshot_id='2026-12-09'"
                )
            ).scalar()
            == 0
        )
    engine.dispose()
