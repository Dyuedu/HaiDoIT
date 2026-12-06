from datetime import UTC, datetime, timedelta

import pytest
import sqlalchemy as sa

from haido_core.steps.common import StepError
from haido_core.steps.removal import applicable_removals, mark_responded, record_removal


def test_fr48_record_response_time_and_effective_date(pg_engine) -> None:
    received = datetime(2026, 12, 6, 21, 0, tzinfo=UTC)
    source_url = "https://itnavi.invalid/jobs/123"
    with pg_engine.begin() as conn:
        request_id = record_removal(conn, "itnavi", source_url, received)
        assert request_id > 0
        assert applicable_removals(conn, received.date()) == (0, set())
        assert applicable_removals(conn, (received + timedelta(days=1)).date()) == (
            request_id, {("itnavi", source_url)},
        )
        state = mark_responded(conn, request_id, received + timedelta(hours=49))
        assert state.responded_at == received + timedelta(hours=49)
        assert not state.on_time
        with pytest.raises(ValueError, match="trước"):
            mark_responded(conn, request_id, received - timedelta(hours=1))
        assert conn.scalar(sa.text("SELECT count(*) FROM haido.removal_requests")) == 1


def test_fr48_late_request_blocks_publish_and_preserves_closed_snapshot(env, scraper_db) -> None:
    from tests.steps.conftest import S

    removed = "https://itnavi.invalid/removed"
    kept = "https://itnavi.invalid/kept"
    for url, company in [(removed, "Alpha"), (kept, "Beta")]:
        scraper_db.job(url, "itnavi", title="Backend Java Developer", company=company, location="Hà Nội")
    scraper_db.day("itnavi", S, [removed, kept])
    env.ingest(S)
    env.lifecycle(S)
    env.aggregate(S)
    env.publish(S)
    later = "2026-11-04"
    scraper_db.day("itnavi", later, [removed, kept])
    env.ingest(later)
    env.lifecycle(later)
    env.aggregate(later)

    with env.write.begin() as conn:
        record_removal(conn, "itnavi", removed, datetime(2026, 11, 4, 1, tzinfo=UTC))
    with pytest.raises(StepError, match="yêu cầu gỡ"):
        env.publish(later)
    env.aggregate(later)
    env.publish(later)

    rows = env.query("""
        SELECT n FROM haido.stat_cells
        WHERE role = 'all' AND scope = 'vn' AND seniority = 'all' AND years = 'any'
        ORDER BY snapshot_id
    """)
    assert rows == [(2,), (1,)]
