"""AD-9, FR-26 — trần lượt theo IP của `POST /api/v1/posting-reads` (#231, AC2) và dẫn về trần cỡ thân (AC1)."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import httpx
import pytest
from posting_samples import BACKEND_TEXT

from haido_api.main import create_app
from haido_api.posting_read import FakePostingReader
from haido_api.rate_limit import (
    ADVISOR_LIMITER,
    DEFAULT_POSTING_RATE_LIMIT,
    POSTING_LIMITER,
    check_posting_rate_limit,
)
from haido_api.routes.posting import router as posting_router
from haido_api.schemas.posting import POSTING_READ_ERRORS

URL = "/api/v1/posting-reads"


@pytest.fixture(autouse=True)
def _reset() -> Iterator[None]:
    ADVISOR_LIMITER.reset()
    POSTING_LIMITER.reset()
    yield
    ADVISOR_LIMITER.reset()
    POSTING_LIMITER.reset()


async def _post(app: Any, headers: dict[str, str] | None = None, client: tuple[str, int] = ("10.0.0.5", 1234), url: str = URL) -> httpx.Response:
    transport = httpx.ASGITransport(app=app, client=client)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        return await c.post(url, json={"text": BACKEND_TEXT}, headers=headers or {})


@pytest.mark.anyio
async def test_gh231_mac_dinh_10_luot_moi_60_giay(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("HAIDO_POSTING_RATE_LIMIT", raising=False)
    assert DEFAULT_POSTING_RATE_LIMIT == 10
    app = create_app()
    codes = [(await _post(app)).status_code for _ in range(11)]
    assert codes == [200] * 10 + [429]


@pytest.mark.anyio
async def test_gh231_vuot_tran_tra_429_rate_limited_co_retry_after_va_khong_goi_nguon(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HAIDO_POSTING_RATE_LIMIT", "2")
    calls = 0

    real = FakePostingReader()

    class _Counting:
        def read(self, text: str) -> Any:
            nonlocal calls
            calls += 1
            return real.read(text)

    app = create_app(posting_reader=_Counting())
    assert (await _post(app)).status_code == 200
    assert (await _post(app)).status_code == 200
    third = await _post(app)
    assert third.status_code == 429 == POSTING_READ_ERRORS["rate_limited"]
    assert third.json()["error"]["code"] == "rate_limited"
    assert third.headers["retry-after"] == "60"
    assert calls == 2


@pytest.mark.anyio
async def test_gh231_khong_tinh_chung_voi_tran_cua_co_van(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HAIDO_POSTING_RATE_LIMIT", "1")
    app = create_app()
    assert (await _post(app)).status_code == 200
    assert (await _post(app)).status_code == 429
    assert ADVISOR_LIMITER.tracked_keys() == 0  # bộ đếm của cố vấn không bị chạm
    assert POSTING_LIMITER.tracked_keys() == 1


@pytest.mark.anyio
async def test_gh231_0_la_tat_tran(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HAIDO_POSTING_RATE_LIMIT", "0")
    app = create_app()
    assert {(await _post(app)).status_code for _ in range(15)} == {200}
    assert POSTING_LIMITER.tracked_keys() == 0


@pytest.mark.anyio
async def test_gh231_gia_tri_hong_roi_ve_mac_dinh(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HAIDO_POSTING_RATE_LIMIT", "nhieu")
    app = create_app()
    codes = [(await _post(app)).status_code for _ in range(11)]
    assert codes[-1] == 429 and codes[:10] == [200] * 10


@pytest.mark.anyio
async def test_gh231_x_forwarded_for_tu_client_khong_tin_cay_khong_mo_them_luot(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HAIDO_POSTING_RATE_LIMIT", "2")
    monkeypatch.delenv("HAIDO_TRUSTED_PROXIES", raising=False)
    app = create_app()
    codes = [(await _post(app, {"x-forwarded-for": f"203.0.113.{i}"})).status_code for i in range(3)]
    assert codes == [200, 200, 429]


@pytest.mark.anyio
async def test_gh231_sau_proxy_tin_cay_moi_client_mot_tran_va_gia_mao_khong_doi_khoa(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HAIDO_POSTING_RATE_LIMIT", "1")
    monkeypatch.setenv("HAIDO_TRUSTED_PROXIES", "10.0.0.0/8")
    app = create_app()
    assert (await _post(app, {"x-forwarded-for": "198.51.100.1"})).status_code == 200
    assert (await _post(app, {"x-forwarded-for": "198.51.100.2"})).status_code == 200
    assert (await _post(app, {"x-forwarded-for": "1.2.3.4, 198.51.100.1"})).status_code == 429


@pytest.mark.anyio
async def test_gh231_than_qua_lon_bi_413_truoc_va_khong_ton_luot(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC1 của #231: trần cỡ đã có từ #230 (tests/api/test_gh230_posting_read_caps.py). Ở đây chỉ giữ thứ tự: 413 đến trước trần
    lượt và không ăn lượt nào."""
    monkeypatch.setenv("HAIDO_POSTING_RATE_LIMIT", "1")
    app = create_app()
    transport = httpx.ASGITransport(app=app, client=("10.0.0.9", 1))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        big = await c.post(URL, content=b"x" * 200_000, headers={"content-type": "application/json"})
        assert big.status_code == 413 and big.json()["error"]["code"] == "text_too_long"
        assert (await c.post(URL, json={"text": BACKEND_TEXT})).status_code == 200


def test_gh231_ham_kiem_la_dependency_cua_route_va_429_khai_trong_openapi() -> None:
    route = next(r for r in posting_router.routes if getattr(r, "path", "") == URL)
    assert any(d.call is check_posting_rate_limit for d in route.dependant.dependencies)  # type: ignore[attr-defined]
    assert "429" in create_app().openapi()["paths"][URL]["post"]["responses"]
