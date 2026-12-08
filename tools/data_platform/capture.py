"""Freeze redacted crawler output on the VPS. Source images retain their own deps."""

import importlib.util
import json
import os
import subprocess
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from tools.data_platform.contracts import canonical, event, snapshot_date, token
from tools.data_platform.store import LocalStore

SOURCES = (
    "zalo",
    "itnavi",
    "careerlink",
    "vietnamworks",
    "topdev",
    "momo",
    "itviec",
    "topcv",
)


def freeze(
    redacted_path, listing_path, *, source, snapshot, batch_id, observed_at, output
):
    """Explicit file input for manual imports and fixtures; never infers a historical date."""
    rows = [
        json.loads(line)
        for line in Path(redacted_path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    unique = {}
    for row in rows:
        record = event(source, snapshot, batch_id, row, observed_at)
        unique[record["event_id"]] = record
    value = {
        "source": source,
        "snapshot_id": snapshot,
        "batch_id": batch_id,
        "observed_at": observed_at.isoformat(),
        "events": sorted(unique.values(), key=lambda r: r["event_id"]),
        "listing": json.loads(Path(listing_path).read_text(encoding="utf-8")),
    }
    LocalStore(Path(output).parent).put(Path(output).name, canonical(value).encode())
    return value


def capture_source(source, snapshot, batch_id, *, root, image, browser_image):
    from zoneinfo import ZoneInfo

    if source not in SOURCES:
        raise ValueError("Unsupported source")
    token(batch_id)
    snapshot_date(snapshot)
    root = Path(root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    frozen = root / "batches" / batch_id / f"{source}.json"
    if frozen.exists():
        return str(frozen)
    if snapshot != datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date().isoformat():
        raise ValueError("Historical runs must replay bronze, never recrawl")
    # Each batch gets a fresh crawler data dir: crawlers append to raw/*.jsonl, so a
    # shared dir would re-freeze every earlier day into today's batch.
    source_data = root / "sources" / source / batch_id
    source_data.mkdir(parents=True, exist_ok=True)
    # The same path must be mounted at the same absolute location inside the worker container.
    # flock matches daily.sh's lock, so legacy and new crawlers cannot overlap.
    import fcntl

    lock_path = Path(os.environ.get("HAIDO_DAILY_LOCK", "/opt/haidoit/logs/daily.lock"))
    with lock_path.open("a") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        selected_image = (
            browser_image if source in ("momo", "itviec", "topcv") else image
        )
        if not selected_image or ":latest" in selected_image:
            raise ValueError("A pinned scraper image is required")
        command = [
            "docker",
            "run",
            "--rm",
            "--shm-size=1g",
            "--mount",
            f"type=bind,source={source_data},target=/app/data",
            "-e",
            f"HAIDO_SNAPSHOT={snapshot}",
            selected_image,
            "pipeline.py",
            "crawl",
            "--sources",
            source,
        ]
        result = subprocess.run(command, check=False, timeout=8 * 3600)
        raw = source_data / "raw" / f"{source}.jsonl"
        seen = source_data / "seen" / snapshot / f"{source}.json"
        if not seen.exists():
            seen.parent.mkdir(parents=True, exist_ok=True)
            seen.write_text(
                canonical(
                    {
                        "job_urls": [],
                        "listing_complete": False,
                        "unresolved": 0,
                        "error": f"crawler exited {result.returncode} without listing",
                    }
                ),
                encoding="utf-8",
            )
        spec = importlib.util.spec_from_file_location(
            "haido_redact", Path(__file__).resolve().parents[2] / "scraper/redact.py"
        )
        redact = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(redact)
        redacted = root / "redacted" / batch_id / f"{source}.jsonl"
        redacted.parent.mkdir(parents=True, exist_ok=True)
        with redacted.open("w", encoding="utf-8") as out:
            for line in (
                raw.read_text(encoding="utf-8").splitlines() if raw.exists() else []
            ):
                if line.strip():
                    out.write(
                        canonical(redact.scrub_row(json.loads(line), Counter())) + "\n"
                    )
        freeze(
            redacted,
            seen,
            source=source,
            snapshot=snapshot,
            batch_id=batch_id,
            observed_at=datetime.now(UTC),
            output=frozen,
        )
    return str(frozen)
