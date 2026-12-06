from fastapi.testclient import TestClient

from haido_api.main import create_app
from haido_core.steps.evaluation import export_completed

_START = {"group": "in_school", "role": "backend", "skills": ["java", "sql", "git"], "clarity": 2, "device": "mobile"}
_FINISH = {"clarity": 4, "will_act": True, "ratings": [5, 3], "preferred": 0}


def test_fr41_fr45_trial_is_anonymous_and_finishes_once(pg_engine, pg_url, monkeypatch) -> None:
    monkeypatch.setenv("HAIDO_EVAL_DATABASE_URL", pg_url)
    client = TestClient(create_app())
    bad = client.post("/api/v1/eval/sessions", json={**_START, "email": "test@example.invalid"})
    assert bad.status_code == 422
    assert "test@example.invalid" not in bad.text
    start = client.post("/api/v1/eval/sessions", json=_START)
    assert start.status_code == 201
    trial = start.json()
    session_id = trial["session_id"]
    assert len(trial["options"]) == 2 and "origins" not in trial
    assert client.post(f"/api/v1/eval/sessions/{session_id}/events", json={"skill": "java", "decision": "know"}).status_code == 204
    assert client.post(f"/api/v1/eval/sessions/{session_id}/complete", json=_FINISH).status_code == 204
    assert client.post(f"/api/v1/eval/sessions/{session_id}/complete", json={**_FINISH, "clarity": 5}).status_code == 409
    with pg_engine.connect() as conn:
        rows = export_completed(conn)
    assert len(rows) == 1
    assert rows[0]["clarity_before"] == 2 and rows[0]["clarity_after"] == 4
    assert rows[0]["decisions"] == {"java": "know"}
    assert "email" not in rows[0] and "cv" not in rows[0]
