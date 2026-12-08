"""#204: không còn chữ nào của CV trong log, trong từng event stream, trong phản hồi hay trong bảng (#119, AD-11)."""

import io
import json
import logging
from xml.sax.saxutils import escape
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from haido_api import advisor_service
from haido_api.main import create_app
from haido_core.extract import AdvisorLlmConfig

_URL = "/api/v1/advisor/roadmap"
_DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
_CANARY = "CANARY-7f3a9c-HAIDO-CV"
_NAME = "Tran Thi Canary Binh"
_EMAIL = "canary.binh@example.invalid"
_SECRETS = (_CANARY, _NAME, _EMAIL, "Truong Dai Hoc Canary")


def _docx() -> bytes:
    lines = [
        _NAME,
        f"Email: {_EMAIL}",
        f"Ma ho so {_CANARY}",
        "Truong Dai Hoc Canary - Backend intern: Java, SQL, PostgreSQL, Git, REST API",
    ]
    body = "".join(f"<w:p><w:r><w:t>{escape(line)}</w:t></w:r></w:p>" for line in lines)
    buf = io.BytesIO()
    with ZipFile(buf, "w") as doc:
        doc.writestr(
            "word/document.xml",
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f"<w:body>{body}</w:body></w:document>",
        )
    return buf.getvalue()


def _fake_llm(_system: str, _user: str) -> str:
    # Trả JSON hỏng để đi cả nhánh ghi log cảnh báo rồi dự phòng.
    return "{not json"


def _post(client: TestClient, *, stream: bool):
    return client.post(
        _URL,
        data={"consent": "true", "role": "backend", "level": "entry"},
        files={"cv": (f"{_CANARY}.docx", _docx(), _DOCX)},
        headers={"Accept": "text/event-stream"} if stream else {},
    )


def _assert_clean(blob: str, where: str) -> None:
    for secret in _SECRETS:
        assert secret not in blob, f"{secret!r} lộ trong {where}"


@pytest.fixture
def _llm_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(advisor_service, "load_advisor_config", lambda: AdvisorLlmConfig(mode="auto"))
    monkeypatch.setattr(advisor_service, "_default_llm_caller", lambda _cfg: _fake_llm)


@pytest.mark.usefixtures("_llm_path")
def test_gh204_json_khong_lo_cv_trong_phan_hoi_va_log(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    response = _post(TestClient(create_app()), stream=False)
    assert response.status_code == 200
    assert response.json()["data"]["cv_gaps"]
    _assert_clean(response.text, "phản hồi JSON")
    _assert_clean(caplog.text, "log")
    _assert_clean(" ".join(str(r.args) for r in caplog.records), "tham số log")


@pytest.mark.usefixtures("_llm_path")
def test_gh204_stream_khong_lo_cv_trong_tung_event_va_log(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    response = _post(TestClient(create_app()), stream=True)
    frames = [line.removeprefix("data: ") for line in response.text.splitlines() if line.startswith("data: ")]
    assert [json.loads(f).get("stage") for f in frames[:-1]] == ["reading", "extracting", "comparing"]
    assert json.loads(frames[-1])["type"] == "result"
    for index, frame in enumerate(frames):
        _assert_clean(frame, f"event {index}")
    _assert_clean(caplog.text, "log")


@pytest.mark.usefixtures("_llm_path")
def test_gh204_bang_thu_nghiem_khong_chua_chu_cv(pg_engine: Engine, pg_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HAIDO_EVAL_DATABASE_URL", pg_url)
    client = TestClient(create_app())
    start = client.post(
        "/api/v1/eval/sessions",
        json={"group": "in_school", "role": "backend", "skills": ["java", "sql", "git"], "clarity": 2, "device": "mobile"},
    )
    assert start.status_code == 201
    session_id = start.json()["session_id"]
    for stream in (False, True):
        _post(client, stream=stream)
    assert client.post(f"/api/v1/eval/sessions/{session_id}/events", json={"skill": "git", "decision": "know"}).status_code == 204
    with pg_engine.connect() as conn:
        tables = conn.execute(
            text("SELECT table_name FROM information_schema.tables WHERE table_schema = 'haido'")
        ).scalars().all()
        assert {"eval_sessions", "eval_events"} <= set(tables)
        for table in tables:
            dump = conn.execute(text(f'SELECT coalesce(string_agg(t::text, chr(10)), \'\') FROM haido."{table}" t')).scalar_one()
            _assert_clean(dump, f"bảng haido.{table}")
