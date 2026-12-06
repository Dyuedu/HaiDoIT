"""Trần lượt theo IP cho các POST công khai (#350).

Khóa là IP của người gửi. Chỉ đọc `X-Forwarded-For` khi kết nối đến từ proxy tin cậy (`HAIDO_TRUSTED_PROXIES`,
danh sách IP/CIDR cách nhau dấu phẩy), và lấy IP không tin cậy ngoài cùng bên phải, như `ProxyHeadersMiddleware`
của uvicorn: phần bên trái do client tự ghi nên không dùng làm khóa. Trần đọc từ `HAIDO_ADVISOR_RATE_LIMIT`
(số lượt mỗi 60 giây, `0` là tắt). `POST /api/v1/posting-reads` dùng cùng cách lấy IP nhưng bộ đếm riêng và trần riêng
`HAIDO_POSTING_RATE_LIMIT` (#231, mặc định 10 mỗi 60 giây, `0` là tắt): tin dán không ăn vào lượt của cố vấn CV. Bộ đếm nằm trong
RAM của tiến trình (prod chạy một worker).
"""

from __future__ import annotations

import ipaddress
import os
import threading
import time
from collections import deque
from collections.abc import Callable, Iterable

from fastapi import Request

from haido_api.errors import RateLimitedError

DEFAULT_ADVISOR_RATE_LIMIT = 20
DEFAULT_POSTING_RATE_LIMIT = 10
WINDOW_SECONDS = 60.0


def _networks(trusted: Iterable[str]) -> list[ipaddress.IPv4Network | ipaddress.IPv6Network]:
    out: list[ipaddress.IPv4Network | ipaddress.IPv6Network] = []
    for item in trusted:
        item = item.strip()
        if not item:
            continue
        try:
            out.append(ipaddress.ip_network(item, strict=False))
        except ValueError:
            continue
    return out


def _is_trusted(host: str, networks: list[ipaddress.IPv4Network | ipaddress.IPv6Network]) -> bool:
    try:
        addr = ipaddress.ip_address(host)
    except ValueError:
        return False
    return any(addr in net for net in networks)


def client_ip(peer: str, forwarded_for: str, *, trusted: Iterable[str]) -> str:
    """IP dùng làm khóa: `peer` nếu nó không phải proxy tin cậy, ngược lại IP không tin cậy phải nhất trong XFF."""
    networks = _networks(trusted)
    if not networks or not _is_trusted(peer, networks):
        return peer
    for raw in reversed([part.strip() for part in forwarded_for.split(",")]):
        try:
            ipaddress.ip_address(raw)
        except ValueError:
            # Giá trị hỏng: không tin phần bên trái nữa.
            return peer
        if not _is_trusted(raw, networks):
            return raw
    return peer


class SlidingWindowLimiter:
    """Đếm lượt theo khóa trong cửa sổ trượt; khóa hết hạn bị bỏ để bộ nhớ không phình."""

    def __init__(self, window_seconds: float = WINDOW_SECONDS, clock: Callable[[], float] = time.monotonic) -> None:
        self._window = window_seconds
        self._clock = clock
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()
        self._last_sweep = clock()

    def hit(self, key: str, *, cap: int) -> bool:
        """Ghi một lượt cho `key`; trả `False` (không ghi) khi đã đủ `cap` lượt trong cửa sổ."""
        now = self._clock()
        with self._lock:
            if now - self._last_sweep >= self._window:
                self._sweep(now)
            q = self._hits.setdefault(key, deque())
            while q and now - q[0] >= self._window:
                q.popleft()
            if len(q) >= cap:
                return False
            q.append(now)
            return True

    def _sweep(self, now: float) -> None:
        for key in [k for k, q in self._hits.items() if not q or now - q[-1] >= self._window]:
            del self._hits[key]
        self._last_sweep = now

    def tracked_keys(self) -> int:
        with self._lock:
            return len(self._hits)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()
            self._last_sweep = self._clock()


ADVISOR_LIMITER = SlidingWindowLimiter()
POSTING_LIMITER = SlidingWindowLimiter()


def _cap_from_env(name: str = "HAIDO_ADVISOR_RATE_LIMIT", default: int = DEFAULT_ADVISOR_RATE_LIMIT) -> int:
    raw = os.environ.get(name, str(default)).strip()
    try:
        return int(raw)
    except ValueError:
        return default


def _enforce(request: Request, limiter: SlidingWindowLimiter, cap: int) -> None:
    if cap <= 0:
        return
    peer = request.client.host if request.client else "unknown"
    trusted = os.environ.get("HAIDO_TRUSTED_PROXIES", "").split(",")
    key = client_ip(peer, request.headers.get("x-forwarded-for", ""), trusted=trusted)
    if not limiter.hit(key, cap=cap):
        raise RateLimitedError()


def check_advisor_rate_limit(request: Request) -> None:
    """Ném `RateLimitedError` (429) khi IP đã gửi quá trần trong 60 giây."""
    _enforce(request, ADVISOR_LIMITER, _cap_from_env())


def check_posting_rate_limit(request: Request) -> None:
    """Như `check_advisor_rate_limit` cho `POST /api/v1/posting-reads`: bộ đếm riêng, trần `HAIDO_POSTING_RATE_LIMIT` (#231)."""
    _enforce(request, POSTING_LIMITER, _cap_from_env("HAIDO_POSTING_RATE_LIMIT", DEFAULT_POSTING_RATE_LIMIT))
