import io
import json

from fastapi.testclient import TestClient
from pypdf import PdfWriter
from pytest import MonkeyPatch

from haido_api import advisor_service
from haido_api.main import create_app
from haido_core.extract import AdvisorLlmConfig

_URL = "/api/v1/advisor/roadmap"


def _docx(text: str) -> bytes:
    from xml.sax.saxutils import escape
    from zipfile import ZipFile

    f = io.BytesIO()
    with ZipFile(f, "w") as doc:
        doc.writestr(
            "word/document.xml",
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f"<w:body><w:p><w:r><w:t>{escape(text)}</w:t></w:r></w:p></w:body></w:document>",
        )
    return f.getvalue()


def _submit(client: TestClient, *, stream: bool = False, consent: str = "true"):
    return client.post(
        _URL,
        data={"consent": consent, "role": "backend", "level": "intern", "have": "git"},
        files={"cv": ("synthetic.docx", _docx("Java SQL PostgreSQL Unit Testing and API development skills only"),
                      "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers={"Accept": "text/event-stream"} if stream else {},
    )


def test_fr12_cv_gaps_use_entry_rates_and_cv_skills_not_saved_ticks(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setattr(advisor_service, "load_advisor_config", lambda: AdvisorLlmConfig(mode="offline"))
    client = TestClient(create_app())
    rates = client.get("/api/v1/skill-rates", params={"role": "backend", "level": "entry"}).json()
    response = _submit(client)
    assert response.status_code == 200
    body = response.json()
    gaps = body["data"]["cv_gaps"]
    assert {row["skill"]: row["rate"] for row in gaps} == {
        row["skill"]: row["rate"] for row in rates["data"]["rows"]
    }
    statuses = {row["skill"]: row["status"] for row in gaps}
    assert statuses["java"] == "in_cv"
    assert statuses["git"] == "missing"
    assert body["meta"]["snapshot_date"] == rates["meta"]["snapshot_date"]


def test_fr12_stream_reports_ordered_progress_then_result(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setattr(advisor_service, "load_advisor_config", lambda: AdvisorLlmConfig(mode="offline"))
    response = _submit(TestClient(create_app()), stream=True)
    assert response.headers["content-type"].startswith("text/event-stream")
    events = [json.loads(line.removeprefix("data: ")) for line in response.text.splitlines() if line.startswith("data: ")]
    assert [event["stage"] for event in events[:-1]] == ["reading", "extracting", "comparing"]
    assert events[-1]["type"] == "result"
    assert "cv_gaps" in events[-1]["body"]["data"]


def test_fr12_stream_upload_keeps_http_consent_error() -> None:
    response = _submit(TestClient(create_app()), stream=True, consent="false")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "cv_consent_required"


def test_fr12_stream_reports_scan_error_without_body() -> None:
    buffer = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.write(buffer)
    response = TestClient(create_app()).post(
        _URL,
        data={"consent": "true", "role": "backend", "level": "entry"},
        files={"cv": ("scan.pdf", buffer.getvalue(), "application/pdf")},
        headers={"Accept": "text/event-stream"},
    )
    assert response.headers["content-type"].startswith("text/event-stream")
    last = next(line for line in reversed(response.text.splitlines()) if line.startswith("data: "))
    event = json.loads(last.removeprefix("data: "))
    assert event["status"] == 422 and event["error"]["code"] == "cv_unreadable"
    assert "scan.pdf" not in response.text
