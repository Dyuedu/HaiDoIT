"""Bronze: keep each day's redacted raw data in the lake, written once (#363, DEC-13 #361).

    python bronze.py                      # today's snapshot, Asia/Ho_Chi_Minh
    python bronze.py --snapshot 2026-12-04

Reads data/redacted/<source>.jsonl and data/seen/<snapshot>/<source>.json, never data/raw
(AD-21: only redacted data leaves the machine). Writes Parquet through the S3 API:

  bronze/postings/source=<s>/snapshot_id=<d>/part-<k>.parquet
      line_no, job_url, ingested_at, payload: the redacted lines not yet in the lake.
  bronze/listings/source=<s>/snapshot_id=<d>/part-<k>.parquet
      the seen file: listing_complete, unresolved, error, job_urls.

Crawlers do not agree on how they write raw files: some append, Zalo and VietnamWorks
rewrite theirs every night, TopCV rebuilds its file from SQLite (#384). So a line is
new when its content hash is not among the payloads already stored for that source,
whatever its position in the file; line_no is its position in today's file. Nothing
else keeps state: the lake is the record. A part is never overwritten or deleted; new
data in the same day becomes the next part. The pipeline's key has no delete right
either (#362).

Exit 1 when the lake is not configured; the nightly run logs it and goes on, so beat
one never depends on the lake.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import pyarrow as pa
import pyarrow.fs as pafs
import pyarrow.parquet as pq

POSTINGS_SCHEMA = pa.schema([
    ("line_no", pa.int64()),
    ("job_url", pa.string()),
    ("ingested_at", pa.timestamp("us", tz="UTC")),
    ("payload", pa.string()),
])

LISTINGS_SCHEMA = pa.schema([
    ("listing_complete", pa.bool_()),
    ("unresolved", pa.int64()),
    ("error", pa.string()),
    ("job_urls", pa.list_(pa.string())),
    ("ingested_at", pa.timestamp("us", tz="UTC")),
])

LISTING_FIELDS = ("listing_complete", "unresolved", "error", "job_urls")


class LakeNotConfigured(RuntimeError):
    pass


@dataclass(frozen=True)
class Result:
    dataset: str
    source: str
    status: str  # written | up_to_date
    rows: int = 0
    path: str | None = None
    skipped: int = 0  # lines of the file already in the lake


def lake_from_env(env=None) -> tuple[pafs.FileSystem, str]:
    """Filesystem and bucket from HAIDO_LAKE_*.

    gs://<bucket>: Google Cloud Storage with Application Default Credentials
    (GOOGLE_APPLICATION_CREDENTIALS). Anything else: an S3 endpoint, any S3 backend."""
    env = os.environ if env is None else env
    endpoint = env.get("HAIDO_LAKE_ENDPOINT")
    if not endpoint:
        raise LakeNotConfigured("HAIDO_LAKE_ENDPOINT not set: the lake is not configured")
    if endpoint.startswith("gs://"):
        return pafs.GcsFileSystem(), endpoint[len("gs://"):].strip("/")
    url = urlparse(endpoint if "://" in endpoint else "http://" + endpoint)
    fs = pafs.S3FileSystem(
        endpoint_override=url.netloc,
        scheme=url.scheme,
        access_key=env.get("HAIDO_LAKE_ACCESS_KEY"),
        secret_key=env.get("HAIDO_LAKE_SECRET_KEY"),
        region=env.get("HAIDO_LAKE_REGION", "us-east-1"),
    )
    return fs, env.get("HAIDO_LAKE_BUCKET", "haido-lake")


def _source_dir(root: str, dataset: str, source: str) -> str:
    return f"{root}/bronze/{dataset}/source={source}"


def _parts(fs: pafs.FileSystem, directory: str, recursive: bool) -> list[str]:
    selector = pafs.FileSelector(directory, recursive=recursive, allow_not_found=True)
    return sorted(
        info.path for info in fs.get_file_info(selector)
        if info.type == pafs.FileType.File and info.base_name.startswith("part-")
        and info.base_name.endswith(".parquet")
    )


def _part_no(path: str) -> int:
    return int(path.rsplit("/", 1)[-1][len("part-"):-len(".parquet")])


def _next_part(fs: pafs.FileSystem, directory: str) -> str:
    existing = [_part_no(p) for p in _parts(fs, directory, recursive=False)]
    return f"{directory}/part-{max(existing, default=-1) + 1}.parquet"


def _write(fs: pafs.FileSystem, path: str, table: pa.Table) -> None:
    with fs.open_output_stream(path) as out:
        pq.write_table(table, out)


def _read_lines(path: Path) -> list[str]:
    with path.open(encoding="utf-8") as fh:
        return [line.rstrip("\r\n") for line in fh if line.strip()]


def _line_hash(line: str) -> bytes:
    return hashlib.sha256(line.encode("utf-8")).digest()


def stored_hashes(fs: pafs.FileSystem, root: str, source: str) -> set[bytes]:
    """Content hashes of every payload of this source already in the lake.

    Computed from the stored payload column, so parts written before #384 count too."""
    hashes: set[bytes] = set()
    for path in _parts(fs, _source_dir(root, "postings", source), recursive=True):
        with fs.open_input_file(path) as fh:
            payloads = pq.read_table(fh, columns=["payload"]).column("payload").to_pylist()
        hashes.update(_line_hash(p) for p in payloads)
    return hashes


def export_postings(fs, root: str, source: str, redacted: Path, snapshot: str, now: datetime) -> Result:
    lines = _read_lines(redacted)
    known = stored_hashes(fs, root, source)
    new_at: list[int] = []
    for i, line in enumerate(lines):
        h = _line_hash(line)
        if h not in known:
            known.add(h)
            new_at.append(i)
    skipped = len(lines) - len(new_at)
    if not new_at:
        return Result("postings", source, "up_to_date", skipped=skipped)
    new = [lines[i] for i in new_at]
    table = pa.table({
        "line_no": new_at,
        "job_url": [json.loads(line).get("job_url") for line in new],
        "ingested_at": [now] * len(new),
        "payload": new,
    }, schema=POSTINGS_SCHEMA)
    directory = f"{_source_dir(root, 'postings', source)}/snapshot_id={snapshot}"
    fs.create_dir(directory, recursive=True)
    path = _next_part(fs, directory)
    _write(fs, path, table)
    return Result("postings", source, "written", len(new), path, skipped)


def export_listing(fs, root: str, seen: Path, snapshot: str, now: datetime) -> Result:
    doc = json.loads(seen.read_text(encoding="utf-8"))
    source = doc.get("source") or seen.stem
    row = {key: doc.get(key) for key in LISTING_FIELDS}
    row["job_urls"] = list(row["job_urls"] or [])
    directory = f"{_source_dir(root, 'listings', source)}/snapshot_id={snapshot}"
    existing = _parts(fs, directory, recursive=False)
    if existing:
        latest = max(existing, key=_part_no)
        with fs.open_input_file(latest) as fh:
            last = pq.read_table(fh).to_pylist()[0]
        if all(last[key] == row[key] for key in LISTING_FIELDS):
            return Result("listings", source, "up_to_date")
    table = pa.Table.from_pylist([{**row, "ingested_at": now}], schema=LISTINGS_SCHEMA)
    fs.create_dir(directory, recursive=True)
    path = _next_part(fs, directory)
    _write(fs, path, table)
    return Result("listings", source, "written", 1, path)


def run(fs, root: str, snapshot: str, redacted_dir: Path, seen_dir: Path, now: datetime) -> list[Result]:
    results = []
    for redacted in sorted(Path(redacted_dir).glob("*.jsonl")):
        results.append(export_postings(fs, root, redacted.stem, redacted, snapshot, now))
    for seen in sorted((Path(seen_dir) / snapshot).glob("*.json")):
        results.append(export_listing(fs, root, seen, snapshot, now))
    return results


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--snapshot", default=None)
    ap.add_argument("--redacted", default="data/redacted")
    ap.add_argument("--seen", default="data/seen")
    args = ap.parse_args(argv)
    if args.snapshot:
        snapshot = args.snapshot
    else:  # lazy: the crawler stack is not needed when the snapshot is given (Airflow)
        from crawlers.base import today_snapshot
        snapshot = today_snapshot()
    try:
        fs, root = lake_from_env()
    except LakeNotConfigured as exc:
        print(f"bronze: {exc}", flush=True)
        return 1
    results = run(fs, root, snapshot, Path(args.redacted), Path(args.seen), datetime.now(timezone.utc))
    for r in results:
        where = f" -> {r.path}" if r.path else ""
        already = f" (already {r.skipped})" if r.dataset == "postings" else ""
        print(f"bronze {r.dataset:8s} {r.source:13s} {r.status:10s} {r.rows:>6d}{already}{where}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
