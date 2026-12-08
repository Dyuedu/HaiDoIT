"""Seeded synthetic Parquet generator; outputs never enter the real bronze namespace."""

import argparse
import random
from datetime import datetime, timedelta
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from tools.data_platform.bronze import EVENT_SCHEMA
from tools.data_platform.contracts import UTC, event


def generate(rows, output, seed=382):
    if rows < 1:
        raise ValueError("rows must be positive")
    target = (
        Path(output)
        / "benchmark"
        / f"seed-{seed}"
        / f"rows-{rows}"
        / "postings.parquet"
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise ValueError("Benchmark output already exists")
    rng = random.Random(seed)
    start = datetime(2026, 12, 8, tzinfo=UTC)
    chunk, previous = [], None
    with pq.ParquetWriter(target, EVENT_SCHEMA, compression="snappy") as writer:
        for index in range(rows):
            if index % 10 == 9:
                record = previous
            else:
                identity = rng.randrange(max(1, rows // 4))
                payload = {
                    "site": "synthetic",
                    "job_url": f"https://synthetic.example/job/{identity}",
                    "company": "Skewed Company"
                    if rng.random() < 0.7
                    else f"Company {identity}",
                    "title": f"Backend Developer {identity % 100}",
                    "description": f"Python SQL variant {index}",
                    "is_synthetic": True,
                }
                record = event(
                    "synthetic",
                    "2026-12-08",
                    f"benchmark-{seed}",
                    payload,
                    start + timedelta(seconds=index),
                )
                previous = record
            chunk.append(record)
            if len(chunk) == 10000:
                writer.write_table(pa.Table.from_pylist(chunk, schema=EVENT_SCHEMA))
                chunk = []
        if chunk:
            writer.write_table(pa.Table.from_pylist(chunk, schema=EVENT_SCHEMA))
    return target


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rows", type=int, required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--seed", type=int, default=382)
    args = parser.parse_args()
    print(generate(args.rows, args.output, args.seed))


if __name__ == "__main__":
    main()
