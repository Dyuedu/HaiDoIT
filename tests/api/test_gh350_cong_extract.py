"""#350 — trần lượt theo IP cho POST /api/v1/advisor/roadmap và dấu vết model trên kết quả."""

from __future__ import annotations

import io
import json
import zipfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest

from haido_api.fake_market import FakeMarket
from haido_api.main import create_app
from haido_api.posting_read import ModelPostingReader
from haido_api.rate_limit import ADVISOR_LIMITER, SlidingWindowLimiter, client_ip
from haido_core.extract import gate as gate_module
from haido_core.extract.gate import ExtractGateConfig
from haido_core.extract_budget import BudgetExhausted
from haido_core.vocab.skills import seed_version


def _docx_bytes(paragraphs: list[str]) -> bytes:
    body = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs)
    xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body}</w:body></w:document>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", xml.encode("utf-8"))
    return buf.getvalue()


def _minimal_pdf(text: str) -> bytes:
    safe = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = f"BT\n/F1 12 Tf\n72 720 Td\n({safe}) Tj\nET\n".encode("latin-1")
    objs = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n",
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        f"5 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode("ascii") + stream + b"endstream\nendobj\n",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offs = [0]
    for obj in objs:
        offs.append(len(out))
        out.extend(obj)
    xref = len(out)
    out.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offs[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii"))
    return bytes(out)


ROOT = Path(__file__).resolve().parents[2]
URL = "/api/v1/advisor/roadmap"


@pytest.fixture(autouse=True)
def _reset_limiter() -> Iterator[None]:
    ADVISOR_LIMITER.reset()
    yield
    ADVISOR_LIMITER.reset()


def _app() -> Any:
    fake = FakeMarket()
    return create_app(
        {"city_shares": fake, "skill_rates": fake, "newcomer_roles": fake, "learning_path": fake, "skill_roles": fake, "posting_check": fake, "city_detail": fake}
    )


async def _post(app: Any, headers: dict[str, str] | None = None, client: tuple[str, int] = ("10.0.0.5", 1234)) -> httpx.Response:
    transport = httpx.ASGITransport(app=app, client=client)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        return await c.post(
            URL,
            files={"cv": ("cv.docx", _docx_bytes(["Backend developer with Java, Spring Boot, SQL, Git and Docker experience in production systems."]), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
            data={"role": "backend", "level": "entry", "consent": "true"},
            headers=headers or {},
        )


@pytest.mark.anyio
async def test_vuot_tran_theo_ip_tra_429_co_retry_after(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HAIDO_ADVISOR_MODE", "offline")
    monkeypatch.setenv("HAIDO_ADVISOR_RATE_LIMIT", "2")
    app = _app()
    assert (await _post(app)).status_code == 200
    assert (await _post(app)).status_code == 200
    third = await _post(app)
    assert third.status_code == 429
    assert third.json()["error"]["code"] == "rate_limited"
    assert third.headers["retry-after"] == "60"


@pytest.mark.anyio
async def test_x_forwarded_for_tu_client_khong_tin_cay_khong_mo_them_luot(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HAIDO_ADVISOR_MODE", "offline")
    monkeypatch.setenv("HAIDO_ADVISOR_RATE_LIMIT", "2")
    monkeypatch.delenv("HAIDO_TRUSTED_PROXIES", raising=False)
    app = _app()
    codes = [(await _post(app, {"x-forwarded-for": f"203.0.113.{i}"})).status_code for i in range(3)]
    # Đổi header mỗi lần không tách thành IP mới khi kết nối không đến từ proxy tin cậy.
    assert codes == [200, 200, 429]


@pytest.mark.anyio
async def test_sau_proxy_tin_cay_moi_client_mot_tran(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HAIDO_ADVISOR_MODE", "offline")
    monkeypatch.setenv("HAIDO_ADVISOR_RATE_LIMIT", "1")
    monkeypatch.setenv("HAIDO_TRUSTED_PROXIES", "10.0.0.0/8")
    app = _app()
    assert (await _post(app, {"x-forwarded-for": "198.51.100.1"})).status_code == 200
    assert (await _post(app, {"x-forwarded-for": "198.51.100.2"})).status_code == 200
    # Giả mạo phần bên trái không đổi được khóa: lấy IP không tin cậy ngoài cùng bên phải.
    assert (await _post(app, {"x-forwarded-for": "1.2.3.4, 198.51.100.1"})).status_code == 429


def test_client_ip_bo_qua_header_khi_khong_co_proxy_tin_cay() -> None:
    assert client_ip("203.0.113.9", "1.1.1.1", trusted=()) == "203.0.113.9"
    assert client_ip("10.0.0.2", "1.1.1.1, 198.51.100.7, 10.0.0.3", trusted=("10.0.0.0/8",)) == "198.51.100.7"
    assert client_ip("10.0.0.2", "", trusted=("10.0.0.0/8",)) == "10.0.0.2"
    assert client_ip("10.0.0.2", "not-an-ip", trusted=("10.0.0.0/8",)) == "10.0.0.2"


def test_bo_dem_khong_phinh_vo_han() -> None:
    now = [0.0]
    limiter = SlidingWindowLimiter(window_seconds=60.0, clock=lambda: now[0])
    for i in range(500):
        assert limiter.hit(f"ip-{i}", cap=5)
    now[0] = 61.0
    assert limiter.hit("ip-new", cap=5)
    assert limiter.tracked_keys() == 1


@pytest.mark.anyio
async def test_ket_qua_llm_ghi_model_prompt_va_phien_ban_config(monkeypatch: pytest.MonkeyPatch) -> None:
    reply = json.dumps(
        {
            "cv_mentions": ["Python", "SQL"],
            "advisor_summary": "CV có Python và SQL.",
            "stages": [
                {"title": "Nền tảng", "choose_one": False, "skills": [
                    {"skill": "python", "prerequisite_for": [], "blurb": "Ngôn ngữ chính.", "resource_title": "Python Docs", "resource_url": "https://docs.python.org/3/"},
                ]},
            ],
        }
    )
    monkeypatch.setenv("HAIDO_ADVISOR_MODE", "llm")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr("haido_api.advisor_service._default_llm_caller", lambda _cfg: lambda _s, _u: reply)
    app = _app()
    transport = httpx.ASGITransport(app=app, client=("10.0.0.5", 1))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        resp = await c.post(
            URL,
            files={"cv": ("cv.pdf", _minimal_pdf("AI Engineer CV with Python, SQL and data pipelines."), "application/pdf")},
            data={"role": "ai_ml", "level": "entry", "consent": "true"},
        )
    assert resp.status_code == 200, resp.text
    trace = resp.json()["data"]["extract"]
    from haido_core.extract.gate import load_gate_config

    cfg = load_gate_config()
    # #108 AC6: thêm vocab_version và số token; llm_caller giả không có usage nên token là null.
    assert trace == {
        "model": cfg.model,
        "prompt_version": cfg.prompt_version,
        "config_version": cfg.config_version,
        "vocab_version": seed_version(),
        "input_tokens": None,
        "output_tokens": None,
    }


@pytest.mark.anyio
async def test_ket_qua_khong_goi_model_thi_extract_la_null(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HAIDO_ADVISOR_MODE", "offline")
    resp = await _post(_app())
    assert resp.status_code == 200, resp.text
    assert resp.json()["data"]["generation_mode"] == "market_fallback"
    assert resp.json()["data"]["extract"] is None


def test_prod_khai_bao_proxy_tin_cay_cho_tran_theo_ip() -> None:
    text = (ROOT / "deploy" / "compose.prod.yml").read_text(encoding="utf-8")
    assert "HAIDO_TRUSTED_PROXIES" in text


def test_proxy_web_chuyen_tiep_x_forwarded_for() -> None:
    route = (ROOT / "web" / "app" / "api" / "[...path]" / "route.ts").read_text(encoding="utf-8")
    assert "x-forwarded-for" in route


# ------------------------------------------------------------- #197, #108 AC5: hết ngân sách thì 429 ở cả hai đường


def _exhausted(*_a: object, **_k: object) -> None:
    raise BudgetExhausted("Đã hết ngân sách phân tích trong kỳ.")


def _model_transport(calls: list[httpx.Request], text: str, usage: dict[str, int] | None = None) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        body: dict[str, Any] = {"model": "claude-haiku-5-5", "stop_reason": "end_turn", "content": [{"type": "text", "text": text}]}
        if usage is not None:
            body["usage"] = usage
        return httpx.Response(200, json=body)

    return httpx.MockTransport(handler)


@pytest.mark.anyio
async def test_gh197_route_co_van_het_ngan_sach_tra_429(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[httpx.Request] = []
    real = httpx.Client
    monkeypatch.setattr(gate_module.httpx, "Client", lambda **kw: real(**{**kw, "transport": _model_transport(calls, "{}")}))
    monkeypatch.setattr(gate_module, "reserve_usage", _exhausted)
    monkeypatch.setenv("HAIDO_ADVISOR_MODE", "auto")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-khong-that")
    resp = await _post(_app())
    assert resp.status_code == 429, resp.text
    assert resp.json()["error"]["code"] == "model_budget_exhausted"
    assert calls == []


POSTING_TEXT = (
    "Công ty Alpha Soft tuyển Backend Developer (Junior). Yêu cầu: 1 năm kinh nghiệm Java, Spring Boot, SQL, Git; "
    "biết Docker, MySQL là lợi thế; ưu tiên có Kafka, Linux và Quarkus. Lương 10-18 triệu. Gửi CV về hr@alphasoft.vn."
)
POSTING_CFG = ExtractGateConfig(model="claude-test-model", prompt_version="posting-read-test", config_version="cfg-test", api_key="sk-test-khong-that")
POSTING_REPLY = json.loads((ROOT / "tests" / "fixtures" / "posting_injection.json").read_text(encoding="utf-8"))["base_reply"]


def test_gh197_route_tin_dan_het_ngan_sach_tra_429(monkeypatch: pytest.MonkeyPatch) -> None:
    from fastapi.testclient import TestClient

    calls: list[httpx.Request] = []
    monkeypatch.setattr(gate_module, "reserve_usage", _exhausted)
    reader = ModelPostingReader(config=POSTING_CFG, transport=_model_transport(calls, json.dumps(POSTING_REPLY)))
    resp = TestClient(create_app(posting_reader=reader), raise_server_exceptions=False).post("/api/v1/posting-reads", json={"text": POSTING_TEXT})
    assert resp.status_code == 429, resp.text
    assert resp.json()["error"]["code"] == "model_budget_exhausted"
    assert calls == []


def test_gh108_ket_qua_tin_dan_ghi_vocab_va_so_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gate_module, "reserve_usage", lambda *_a, **_k: None)
    usage = {"input_tokens": 900, "cache_read_input_tokens": 100, "output_tokens": 220}
    reader = ModelPostingReader(config=POSTING_CFG, transport=_model_transport([], json.dumps(POSTING_REPLY), usage))
    data = reader.read(POSTING_TEXT).data
    assert (data.model_id, data.prompt_version, data.vocab_version) == ("claude-haiku-5-5", "posting-read-test", seed_version())
    assert (data.input_tokens, data.output_tokens) == (1000, 220)


def test_gh108_tin_dan_khong_goi_model_thi_token_la_null() -> None:
    reader = ModelPostingReader(config=POSTING_CFG, llm_caller=lambda _s, _u: "{}")
    data = reader.read("ngắn").data
    assert data.reason == "too_short"
    assert (data.input_tokens, data.output_tokens) == (None, None)
