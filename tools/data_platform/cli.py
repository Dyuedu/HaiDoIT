"""python -m tools.data_platform.cli --help. Cloud and publication are explicit opt-ins."""

import argparse
import json
import os
import re
from datetime import datetime
from pathlib import Path

from tools.data_platform.bronze import commit_batch, read_batch
from tools.data_platform.capture import freeze
from tools.data_platform.contracts import canonical
from tools.data_platform.control import admit_cutover, replay_dates
from tools.data_platform.store import GCSStore, LocalStore
from tools.data_platform.warehouse import build_snapshot


def store_from_args(args):
    return GCSStore(args.bucket) if args.bucket else LocalStore(args.root)


def commit_frozen(store, path):
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    return commit_batch(
        store,
        value["events"],
        value["listing"],
        source=value["source"],
        snapshot=value["snapshot_id"],
        batch_id=value["batch_id"],
        captured_at=value["observed_at"],
    )


def _manifest_day(key):
    match = re.search(r"/snapshot_id=(\d{4}-\d{2}-\d{2})/", key)
    if not match:
        raise ValueError(f"Unexpected bronze manifest key: {key}")
    return match.group(1)


def snapshot_manifests(store, snapshot):
    """Committed manifests of one day, chosen from object paths without downloading."""
    return [k for k in store.list("bronze") if _manifest_day(k) == snapshot]


def manifests_until(store, snapshot):
    """Committed manifests up to and including a day, chosen from object paths."""
    return [k for k in store.list("bronze") if _manifest_day(k) <= snapshot]


def history_at(store, snapshot):
    history = [read_batch(store, key) for key in manifests_until(store, snapshot)]
    if not any(m["snapshot_id"] == snapshot for _, _, m in history):
        raise ValueError(
            f"No committed bronze for snapshot {snapshot}; refusing to fabricate history"
        )
    return history


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    export = sub.add_parser(
        "export", help="Freeze explicitly redacted JSONL and commit a batch"
    )
    for flag in (
        "source",
        "snapshot",
        "batch-id",
        "redacted",
        "listing",
        "observed-at",
        "spool",
    ):
        export.add_argument(f"--{flag}", required=True)
    for command in ("export", "replay", "load"):
        p = export if command == "export" else sub.add_parser(command)
        group = p.add_mutually_exclusive_group(required=True)
        group.add_argument("--root")
        group.add_argument("--bucket")
        if command == "replay":
            p.add_argument("--start", required=True)
            p.add_argument("--end", required=True)
            p.add_argument("--output", required=True)
            p.add_argument("--duckdb", action="store_true")
        if command == "load":
            for flag in ("manifest", "project", "dataset"):
                p.add_argument(f"--{flag}", required=True)
            p.add_argument("--attempt", type=int, default=0)
    gate = sub.add_parser("check-cutover")
    gate.add_argument("--evidence", required=True)
    gate.add_argument("--warehouse", action="store_true")
    init = sub.add_parser("init-serving")
    init.add_argument("--database-env", default="HAIDO_SERVING_DATABASE_URL")
    legacy = sub.add_parser(
        "import-legacy",
        help="Export a closed legacy baseline in a read-only transaction",
    )
    legacy.add_argument("--cutoff", required=True)
    legacy.add_argument("--database-env", default="HAIDO_LEGACY_DATABASE_URL")
    storage = legacy.add_mutually_exclusive_group(required=True)
    storage.add_argument("--root")
    storage.add_argument("--bucket")
    lab = sub.add_parser(
        "lab",
        help="Run fixtures through bronze, domain bridge and real dbt SQL locally",
    )
    lab.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    if args.command == "export":
        freeze(
            args.redacted,
            args.listing,
            source=args.source,
            snapshot=args.snapshot,
            batch_id=args.batch_id,
            observed_at=datetime.fromisoformat(args.observed_at),
            output=args.spool,
        )
        print(
            canonical(
                {"manifest_key": commit_frozen(store_from_args(args), args.spool)}
            )
        )
    elif args.command == "load":
        from tools.data_platform.cloud import load_raw

        print(
            canonical(
                load_raw(
                    store_from_args(args),
                    args.manifest,
                    args.project,
                    args.dataset,
                    attempt=args.attempt,
                )
            )
        )
    elif args.command == "replay":
        store = store_from_args(args)
        output = LocalStore(args.output)
        for day in replay_dates(args.start, args.end):
            bundle = build_snapshot(history_at(store, day), day)
            output.put(f"{day}.json", canonical(bundle).encode())
            if args.duckdb:
                from tools.data_platform.local_lab import prepare_duckdb

                prepare_duckdb(bundle, Path(args.output) / f"{day}.duckdb")
            print(canonical({"snapshot_id": day, "status": bundle["status"]}))
    elif args.command == "check-cutover":
        admit_cutover(
            json.loads(Path(args.evidence).read_text(encoding="utf-8")),
            warehouse=args.warehouse,
        )
        print(
            "cutover evidence accepted; this command does not switch production ownership"
        )
    elif args.command == "import-legacy":
        import sqlalchemy as sa

        from tools.data_platform.contracts import digest
        from tools.data_platform.legacy import export_baseline

        engine = sa.create_engine(os.environ[args.database_env])
        try:
            baseline = export_baseline(engine, args.cutoff)
        finally:
            engine.dispose()
        key = f"baselines/cutoff={args.cutoff}/{digest(baseline)}.json"
        store_from_args(args).put(key, canonical(baseline).encode())
        print(canonical({"baseline_key": key, "cutoff": args.cutoff}))
    elif args.command == "init-serving":
        import sqlalchemy as sa

        from tools.data_platform.serving import initialize_serving

        engine = sa.create_engine(os.environ[args.database_env])
        try:
            initialize_serving(engine)
        finally:
            engine.dispose()
        print("publication receipts initialized")
    elif args.command == "lab":
        from tools.data_platform.jobs import run_dbt
        from tools.data_platform.local_lab import prepare_duckdb

        fixtures = Path(__file__).with_name("fixtures")
        output = Path(args.output).resolve()
        output.mkdir(parents=True, exist_ok=True)
        freeze(
            fixtures / "zalo.redacted.jsonl",
            fixtures / "zalo.listing.json",
            source="zalo",
            snapshot="2026-12-08",
            batch_id="lab-zalo-1",
            observed_at=datetime.fromisoformat("2026-12-08T00:00:00+00:00"),
            output=output / "frozen.json",
        )
        store = LocalStore(output / "lake")
        manifest = commit_frozen(store, output / "frozen.json")
        for _ in range(2):
            assert commit_frozen(store, output / "frozen.json") == manifest
        bundle = build_snapshot([read_batch(store, manifest)], "2026-12-08")
        LocalStore(output).put("bundle.json", canonical(bundle).encode())
        database = output / "warehouse.duckdb"
        prepare_duckdb(bundle, database)
        run_dbt(
            "2026-12-08",
            target="local",
            env={
                "HAIDO_DUCKDB_PATH": str(database),
                "DBT_TARGET_PATH": str(output / "dbt-target"),
                "DBT_LOG_PATH": str(output / "dbt-logs"),
            },
        )
        print(
            canonical(
                {
                    "snapshot_id": "2026-12-08",
                    "status": "validated",
                    "output": str(output),
                }
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
