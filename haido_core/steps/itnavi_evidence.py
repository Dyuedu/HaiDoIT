"""Xuất số liệu ba đêm ITnavi từ kho, không gọi lại trang nguồn."""

import argparse
import json
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from itertools import pairwise

import sqlalchemy as sa

from haido_core.db.engine import make_read_engine


@dataclass(frozen=True, slots=True)
class Night:
    snapshot_id: date
    complete: bool
    listed: int
    gone: int | None


def meets_criteria(nights: list[Night]) -> bool:
    if len(nights) != 3 or any(not night.complete or night.listed <= 0 or night.gone is None for night in nights):
        return False
    if any(b.snapshot_id - a.snapshot_id != timedelta(days=1) for a, b in pairwise(nights)):
        return False
    minimum = min(n.listed for n in nights)
    if (max(n.listed for n in nights) - minimum) * 10 > minimum:
        return False
    return all(n.gone is not None and n.gone * 10 < n.listed for n in nights)


_REPORT = sa.text("""
    WITH last_three AS (
        SELECT id, snapshot_id, success, seen_count
        FROM haido.pipeline_runs
        WHERE source = 'itnavi' AND snapshot_id <= :through
        ORDER BY snapshot_id DESC LIMIT 3
    )
    SELECT current.snapshot_id, current.success AS complete, current.seen_count AS listed,
           CASE WHEN previous.id IS NULL THEN NULL ELSE (
               SELECT COUNT(*) FROM haido.job_observations old
               WHERE old.pipeline_run_id = previous.id AND NOT EXISTS (
                   SELECT 1 FROM haido.job_observations new
                   WHERE new.pipeline_run_id = current.id AND new.posting_id = old.posting_id
               )
           ) END AS gone
    FROM last_three current
    LEFT JOIN LATERAL (
        SELECT id FROM haido.pipeline_runs
        WHERE source = 'itnavi' AND success AND snapshot_id < current.snapshot_id
        ORDER BY snapshot_id DESC LIMIT 1
    ) previous ON TRUE
    ORDER BY current.snapshot_id
""")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--through", required=True, type=date.fromisoformat)
    args = parser.parse_args()
    engine = make_read_engine()
    try:
        with engine.connect() as conn:
            nights = [Night(**row) for row in conn.execute(_REPORT, {"through": args.through}).mappings()]
    finally:
        engine.dispose()
    passed = meets_criteria(nights)
    print(json.dumps({"pass": passed, "nights": [asdict(night) for night in nights]}, default=str))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
