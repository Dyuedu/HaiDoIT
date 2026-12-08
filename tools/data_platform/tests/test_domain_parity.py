"""Compare the new bridge with the actual legacy ingest/lifecycle/aggregate steps."""

import os
from datetime import datetime

import pytest
import sqlalchemy as sa

from tools.data_platform.contracts import UTC, event
from tools.data_platform.warehouse import build_snapshot


def test_bundle_matches_legacy_postgres_aggregates():
    url = os.environ.get("HAIDO_PLATFORM_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Requires an isolated migrated PostgreSQL database")
    from haido_core.config import load_rules
    from haido_core.db import tables
    from haido_core.db.scraper_source import (
        SourceFactsRow,
        SourceObservationRow,
        SourceRunRow,
        SourceSnapshot,
    )
    from haido_core.steps.aggregate import aggregate_snapshot
    from haido_core.steps.ingest import ingest_snapshot
    from haido_core.steps.lifecycle import lifecycle_snapshot

    day = "2026-12-10"
    payloads = [
        {
            "job_url": "https://zalo.example/parity/1",
            "company": "Parity Company",
            "title": "Backend Developer",
            "location": "Ho Chi Minh",
            "description": "Requirements: Python SQL",
            "job_level": "Junior",
        },
        {
            "job_url": "https://zalo.example/parity/2",
            "company": "Parity Company",
            "title": "Backend Developer",
            "location": "Ha Noi",
            "description": "Requirements: Java PostgreSQL",
            "job_level": "Senior",
        },
    ]
    source_facts = tuple(
        SourceFactsRow(
            p["job_url"],
            p["title"],
            p["company"],
            p["location"],
            None,
            p["job_level"],
            text=p["description"],
        )
        for p in payloads
    )

    class Reader:
        def read(self, snapshot):
            return SourceSnapshot(
                (SourceRunRow("zalo", True, len(payloads), None),),
                tuple(SourceObservationRow(p["job_url"], "zalo") for p in payloads),
                source_facts,
            )

        def read_facts(self, urls):
            return tuple(f for f in source_facts if f.job_url in urls)

    engine = sa.create_engine(url)
    rules = load_rules()
    # The serving test may have an earlier snapshot. The legacy baseline legitimately
    # includes it, so build an isolated source population by using fresh parity URLs
    # and a one-day measurement window for this comparison.
    from dataclasses import replace
    from datetime import date

    rules = replace(rules, window_days=1)
    ingest_snapshot(day, engine=engine, reader=Reader(), rules=rules)
    lifecycle_snapshot(day, engine=engine, rules=rules)
    aggregate_snapshot(day, engine=engine, rules=rules)
    events = [
        event("zalo", day, "parity-1", p, datetime(2026, 12, 10, tzinfo=UTC))
        for p in payloads
    ]
    # Pass the same frozen rules to both paths; no global production configuration edits.
    bundle = build_snapshot(
        [
            (
                events,
                {
                    "job_urls": [p["job_url"] for p in payloads],
                    "listing_complete": True,
                },
                {"source": "zalo", "snapshot_id": day, "batch_id": "parity-1"},
            )
        ],
        day,
        rules=rules,
    )
    for name in ("stat_cells", "stat_city_shares", "stat_skill_rates", "stat_sources"):
        table = getattr(tables, name)
        with engine.connect() as conn:
            actual = [
                dict(r)
                for r in conn.execute(
                    sa.select(table).where(
                        table.c.snapshot_id == date.fromisoformat(day)
                    )
                ).mappings()
            ]
        for row in actual:
            row["snapshot_id"] = row["snapshot_id"].isoformat()
        from tools.data_platform.contracts import canonical

        assert sorted(actual, key=canonical) == sorted(
            bundle["tables"][name], key=canonical
        ), name
    engine.dispose()
