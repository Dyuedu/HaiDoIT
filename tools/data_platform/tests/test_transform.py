import pytest

from tools.data_platform.tests.test_batches import batch
from tools.data_platform.transform import dedupe, normalize, skill_mart


def test_normalization_stable_and_quarantines_missing_identity():
    rows = batch()
    bad = dict(rows[0], event_id="bad", payload="{}")
    good, quarantine = normalize([*rows, *rows, bad])
    assert len(good) == 1
    assert quarantine[0]["event_id"] == "bad"
    assert normalize(list(reversed([*rows, *rows, bad]))) == (good, quarantine)


def test_skill_union_null_empty_and_dense_zero_rows():
    rows = [
        {
            "cluster_id": "a",
            "role": "backend",
            "seniority": "junior",
            "skills": ["python"],
        },
        {
            "cluster_id": "a",
            "role": "backend",
            "seniority": "junior",
            "skills": ["sql"],
        },
        {"cluster_id": "b", "role": "backend", "seniority": "junior", "skills": []},
        {"cluster_id": "c", "role": "backend", "seniority": "junior", "skills": None},
    ]
    result = skill_mart(rows, ["python", "sql", "java"])
    assert result == [
        {"skill": "java", "n": 3, "n_with": 0, "n_scanned": 2, "rate": 0.0},
        {"skill": "python", "n": 3, "n_with": 1, "n_scanned": 2, "rate": 0.5},
        {"skill": "sql", "n": 3, "n_with": 1, "n_scanned": 2, "rate": 0.5},
    ]


def test_unknown_skill_rejected():
    with pytest.raises(ValueError, match="vocab"):
        skill_mart([{"cluster_id": "a", "skills": ["unknown"]}], ["python"])


def test_extraction_dedupe_retains_every_content_version_in_membership():
    import json
    from datetime import datetime

    from tools.data_platform.contracts import UTC, event

    events = batch()
    payload = json.loads(events[0]["payload"])
    payload["description"] += " Java"
    events.append(
        event("zalo", "2026-12-08", "run-1", payload, datetime(2026, 12, 8, tzinfo=UTC))
    )
    good, _ = normalize(events)
    winners, members = dedupe(good)
    assert len(winners) == 1
    assert {r["event_id"] for r in members} == {r["event_id"] for r in good}


def test_bad_payload_types_are_quarantined_without_losing_identity():
    import json
    from datetime import datetime

    from tools.data_platform.contracts import UTC, event

    payload = json.loads(batch()[0]["payload"])
    payload["company"] = 42
    record = event(
        "zalo", "2026-12-08", "run-1", payload, datetime(2026, 12, 8, tzinfo=UTC)
    )
    good, quarantine = normalize([record])
    assert good == []
    assert quarantine[0]["event_id"] == record["event_id"]
    assert "company" in quarantine[0]["reason"]
