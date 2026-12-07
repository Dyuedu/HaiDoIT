import json
from datetime import date

import pytest
import sqlalchemy as sa

from haido_core.steps.seed_backfill import import_seed_backfill


def test_dat15_imports_once_and_stays_separate(pg_engine, tmp_path) -> None:
    path = tmp_path / "historical.jsonl"
    marker = "RAW-TEXT-MUST-NOT-BE-STORED"
    rows = [
        {"site": "itnavi", "job_url": "https://itnavi.invalid/1", "skills": ["Java", "SQL"],
         "description": marker},
        {"site": "momo", "job_url": "https://momo.invalid/1", "skills": ["Git"],
         "text_provenance": "raw"},
    ]
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    day = date(2026, 11, 1)
    first = import_seed_backfill(pg_engine, path, day, "rewritten_en")
    assert first.created and first.rows == 2
    existing = import_seed_backfill(pg_engine, path, day, "rewritten_en")
    assert not existing.created and existing.sha256 == first.sha256
    with pg_engine.connect() as conn:
        persisted = conn.execute(sa.text("SELECT * FROM haido.seed_backfill_postings ORDER BY source")).mappings().all()
        assert [row["text_provenance"] for row in persisted] == ["rewritten_en", "raw"]
        assert persisted[0]["skill_codes"] == ["java", "sql"]
        assert all(row["times_seen"] == 1 for row in persisted)
        assert marker not in repr(persisted)
        assert conn.scalar(sa.text("SELECT count(*) FROM haido.snapshots")) == 0
    path.write_text(json.dumps(rows[0]), encoding="utf-8")
    with pytest.raises(ValueError, match="đã nạp"):
        import_seed_backfill(pg_engine, path, day, "rewritten_en")
