"""#196: CV scan hoặc không đọc được bị báo trong một giây, qua cả đường JSON lẫn stream."""

import io
import json
import time

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter

from haido_api.main import create_app

_URL = "/api/v1/advisor/roadmap"


def _scan_pdf(pages: int = 50) -> bytes:
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=612, height=792)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


@pytest.mark.parametrize("stream", [False, True])
def test_gh196_cv_scan_dai_bao_cv_unreadable_trong_1_giay(stream: bool) -> None:
    client = TestClient(create_app())
    body = _scan_pdf()
    started = time.perf_counter()
    response = client.post(
        _URL,
        data={"consent": "true", "role": "backend", "level": "entry"},
        files={"cv": ("scan-dai.pdf", body, "application/pdf")},
        headers={"Accept": "text/event-stream"} if stream else {},
    )
    elapsed = time.perf_counter() - started
    if stream:
        last = next(line for line in reversed(response.text.splitlines()) if line.startswith("data: "))
        error = json.loads(last.removeprefix("data: "))
        assert error["status"] == 422
    else:
        assert response.status_code == 422
        error = response.json()
    assert error["error"]["code"] == "cv_unreadable"
    assert "tự chọn kỹ năng" in error["error"]["message"]
    assert elapsed < 1.0
