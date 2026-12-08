"""#203: một lần chạy CV đọc được xong trong 15 giây, có đo thời gian, kể cả khi mô hình chậm."""

import io
import json
import logging
import threading
import time
from xml.sax.saxutils import escape
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient

from haido_api import advisor_service
from haido_api.main import create_app
from haido_core.extract import AdvisorLlmConfig

_URL = "/api/v1/advisor/roadmap"
_DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
_CV = "Backend intern: Java, SQL, PostgreSQL, Git, unit testing va REST API"


def _docx(text: str) -> bytes:
    buf = io.BytesIO()
    with ZipFile(buf, "w") as doc:
        doc.writestr(
            "word/document.xml",
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f"<w:body><w:p><w:r><w:t>{escape(text)}</w:t></w:r></w:p></w:body></w:document>",
        )
    return buf.getvalue()


def _reply() -> str:
    return json.dumps(
        {
            "cv_mentions": ["Java", "SQL"],
            "advisor_summary": "CV đã có Java và SQL.",
            "stages": [
                {
                    "title": "Nền tảng",
                    "choose_one": False,
                    "skills": [
                        {
                            "skill": "java",
                            "prerequisite_for": [],
                            "blurb": "Ngôn ngữ chính của backend.",
                            "resource_title": "Dev.java",
                            "resource_url": "https://dev.java/learn/",
                        }
                    ],
                }
            ],
        }
    )


def _post(client: TestClient, *, stream: bool = False):
    return client.post(
        _URL,
        data={"consent": "true", "role": "backend", "level": "entry"},
        files={"cv": ("cv.docx", _docx(_CV), _DOCX)},
        headers={"Accept": "text/event-stream"} if stream else {},
    )


def _use_caller(monkeypatch: pytest.MonkeyPatch, caller, *, timeout: float = 14.0) -> None:
    monkeypatch.setattr(advisor_service, "load_advisor_config", lambda: AdvisorLlmConfig(mode="auto", timeout_seconds=timeout))
    monkeypatch.setattr(advisor_service, "_default_llm_caller", lambda _cfg: caller)


def test_gh203_han_tong_la_15_giay_va_thoi_gian_cho_mo_hinh_nam_trong_han() -> None:
    assert advisor_service.RUN_BUDGET_SECONDS == 15.0
    reserve = advisor_service.POST_MODEL_RESERVE_SECONDS
    assert 0 < reserve < 15.0
    # Cấu hình 14 giây cộng thời gian đọc CV không được vượt 15 giây.
    assert advisor_service.model_wait_seconds(elapsed=0.5, cfg_timeout=14.0) == pytest.approx(15.0 - reserve - 0.5)
    assert advisor_service.model_wait_seconds(elapsed=0.0, cfg_timeout=3.0) == 3.0
    assert advisor_service.model_wait_seconds(elapsed=20.0, cfg_timeout=14.0) == 0.0
    for elapsed in (0.0, 0.5, 2.0, 9.0):
        assert elapsed + advisor_service.model_wait_seconds(elapsed=elapsed, cfg_timeout=14.0) + reserve <= 15.0


def test_gh203_mo_hinh_cham_duoi_han_van_xong_duoi_15_giay(monkeypatch: pytest.MonkeyPatch) -> None:
    def slow(_system: str, _user: str) -> str:
        time.sleep(0.3)
        return _reply()

    _use_caller(monkeypatch, slow)
    client = TestClient(create_app())
    started = time.perf_counter()
    response = _post(client)
    elapsed = time.perf_counter() - started
    assert response.status_code == 200
    assert response.json()["data"]["generation_mode"] == "llm"
    assert elapsed < 15.0


@pytest.mark.parametrize("stream", [False, True])
def test_gh203_mo_hinh_qua_han_tra_du_phong_trong_han_tong(monkeypatch: pytest.MonkeyPatch, stream: bool) -> None:
    release = threading.Event()

    def stuck(_system: str, _user: str) -> str:
        release.wait(5.0)
        return _reply()

    # Hạn tổng thu nhỏ còn 1,5 giây để test nhanh; cấu hình mô hình vẫn 14 giây, nên chỉ hạn tổng mới cắt được lần chờ.
    monkeypatch.setattr(advisor_service, "RUN_BUDGET_SECONDS", 1.5)
    monkeypatch.setattr(advisor_service, "POST_MODEL_RESERVE_SECONDS", 0.5)
    _use_caller(monkeypatch, stuck)
    # Giữ một vòng lặp sự kiện cho cả client (như máy chủ thật): luồng mô hình còn treo không chặn phản hồi đã gửi.
    with TestClient(create_app()) as client:
        started = time.perf_counter()
        try:
            response = _post(client, stream=stream)
            elapsed = time.perf_counter() - started
        finally:
            release.set()
    if stream:
        events = [json.loads(line.removeprefix("data: ")) for line in response.text.splitlines() if line.startswith("data: ")]
        assert [e["stage"] for e in events[:-1]] == ["reading", "extracting", "comparing"]
        body = events[-1]["body"]
    else:
        assert response.status_code == 200
        body = response.json()
    assert body["data"]["generation_mode"] == "market_fallback"
    assert elapsed < 4.0
    assert elapsed < 15.0


def test_gh203_ghi_log_thoi_gian_chay_khong_kem_noi_dung_cv(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr(advisor_service, "load_advisor_config", lambda: AdvisorLlmConfig(mode="offline"))
    caplog.set_level(logging.INFO, logger="haido_api.advisor_service")
    response = _post(TestClient(create_app()))
    assert response.status_code == 200
    timing = [r.getMessage() for r in caplog.records if "advisor_roadmap_elapsed_ms=" in r.getMessage()]
    assert len(timing) == 1
    assert "PostgreSQL" not in caplog.text and "Backend intern" not in caplog.text
