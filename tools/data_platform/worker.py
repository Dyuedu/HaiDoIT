"""Bounded pipeline steps, run by the VPS cron (capture/export) and GitHub Actions (the rest)."""

import argparse
import json
import os
from pathlib import Path

from tools.data_platform.contracts import canonical, digest, snapshot_date, token


def read_evidence(value, store=None):
    """Evidence JSON from a local path or a gs://bucket/key URI."""
    if value.startswith("gs://"):
        bucket, _, key = value.removeprefix("gs://").partition("/")
        if not bucket or not key:
            raise ValueError("Expected gs://bucket/key evidence URI")
        if store is None:
            from tools.data_platform.store import GCSStore as store
        return json.loads(store(bucket).get(key))
    return json.loads(Path(value).read_text(encoding="utf-8"))


def silver_history(store, keys, *, use_spark, spark):
    """Spark is an opt-in learning path; daily builds read verified bronze directly."""
    if use_spark:
        return spark(store, keys)
    from tools.data_platform.bronze import read_batch

    return [read_batch(store, key) for key in keys]


def execute(action, payload):
    from tools.data_platform.capture import capture_source
    from tools.data_platform.cli import (
        commit_frozen,
        manifests_until,
        snapshot_manifests,
    )
    from tools.data_platform.cloud import load_raw
    from tools.data_platform.control import admit_cutover
    from tools.data_platform.jobs import cloud_warehouse, spark_batch
    from tools.data_platform.serving import bundle_checksum, publish_bundle
    from tools.data_platform.store import GCSStore

    snapshot = snapshot_date(payload["snapshot_id"])
    batch_id = token(payload["batch_id"])
    if action == "check-schedule":
        from tools.data_platform.costs import admit_schedule

        admit_schedule(read_evidence(os.environ["HAIDO_COST_EVIDENCE"]))
        return {"status": "cost_pilot_accepted"}
    if action == "capture":
        return {
            "frozen": capture_source(
                payload["source"],
                snapshot,
                batch_id,
                root=os.environ["HAIDO_CAPTURE_ROOT"],
                image=os.environ["HAIDO_SCRAPER_IMAGE"],
                browser_image=os.environ["HAIDO_SCRAPER_BROWSER_IMAGE"],
            )
        }
    if os.environ.get("HAIDO_CLOUD_EXECUTION_ENABLED") != "1":
        raise ValueError(
            "Cloud execution is disabled until project/IAM and cost pilot are configured"
        )
    store = GCSStore(os.environ["HAIDO_BRONZE_BUCKET"])
    if action == "manifests":
        keys = snapshot_manifests(store, snapshot)
        if not keys:
            raise ValueError(
                f"No committed bronze for {snapshot}; did the VPS capture run?"
            )
        return {"manifests": keys}
    if action == "export":
        return {"manifest": commit_frozen(store, payload["frozen"])}
    if action == "load":
        return load_raw(
            store,
            payload["manifest"],
            os.environ["GOOGLE_CLOUD_PROJECT"],
            os.environ["HAIDO_RAW_DATASET"],
            attempt=payload.get("attempt", 0),
        )
    if action == "build":
        keys = manifests_until(store, snapshot)
        if not snapshot_manifests(store, snapshot):
            raise ValueError("No committed bronze for requested snapshot")
        history = silver_history(
            store,
            keys,
            use_spark=os.environ.get("HAIDO_SPARK_ENABLED") == "1",
            spark=lambda store, keys: spark_batch(
                store,
                keys,
                project=os.environ["GOOGLE_CLOUD_PROJECT"],
                artifact_bucket=os.environ["HAIDO_ARTIFACT_BUCKET"],
                service_account=os.environ["HAIDO_SPARK_SERVICE_ACCOUNT"],
                subnetwork=os.environ["HAIDO_SPARK_SUBNETWORK"],
                attempt=payload.get("attempt", 0),
            ),
        )
        baseline = (
            json.loads(store.get(os.environ["HAIDO_BASELINE_KEY"]))
            if os.environ.get("HAIDO_BASELINE_KEY")
            else None
        )
        bundle, validation = cloud_warehouse(
            history,
            snapshot,
            project=os.environ["GOOGLE_CLOUD_PROJECT"],
            run_id=batch_id,
            baseline=baseline,
        )
        artifacts = GCSStore(os.environ["HAIDO_ARTIFACT_BUCKET"])
        signature = digest([batch_id, bundle_checksum(bundle)])
        key = f"validated/snapshot_id={snapshot}/{signature}.json"
        artifacts.put(
            key,
            canonical(
                {
                    "bundle": bundle,
                    "checksum": bundle_checksum(bundle),
                    "validation": validation,
                }
            ).encode(),
        )
        return {"artifact": key, "snapshot_id": snapshot, "status": bundle["status"]}
    if action == "publish":
        if os.environ.get("HAIDO_PUBLISH_ENABLED") != "1":
            return {"status": "shadow_only", "artifact": payload["artifact"]}
        import sqlalchemy as sa

        evidence = read_evidence(os.environ["HAIDO_CUTOVER_EVIDENCE"])
        admit_cutover(evidence, warehouse=True)
        artifacts = GCSStore(os.environ["HAIDO_ARTIFACT_BUCKET"])
        artifact = json.loads(artifacts.get(payload["artifact"]))
        if artifact["checksum"] != bundle_checksum(
            artifact["bundle"]
        ) or not artifact.get("validation"):
            raise ValueError("Invalid validation receipt")
        if artifact["bundle"]["snapshot_id"] != snapshot:
            raise ValueError("Artifact snapshot mismatch")
        engine = sa.create_engine(os.environ["HAIDO_SERVING_DATABASE_URL"])
        try:
            return {
                "status": publish_bundle(engine, artifact["bundle"], validated=True)
            }
        finally:
            engine.dispose()
    raise ValueError(f"Unknown worker action: {action}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action",
        choices=[
            "capture",
            "export",
            "manifests",
            "load",
            "build",
            "publish",
            "check-schedule",
        ],
    )
    parser.add_argument(
        "payload", help="JSON envelope; credentials are read only from environment"
    )
    args = parser.parse_args()
    print("HAIDO_RESULT=" + canonical(execute(args.action, json.loads(args.payload))))


if __name__ == "__main__":
    main()
