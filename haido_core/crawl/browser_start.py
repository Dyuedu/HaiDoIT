"""Khởi động Chrome của nodriver cho chắc hơn trên VPS yếu (#398).

nodriver 0.50.99 chỉ chờ Chrome mở cổng DevTools khoảng 2,75 s rồi báo
"Failed to connect to browser". Lần chạy nguội lúc 2 giờ sáng với profile lớn
đo được 3,3–3,9 s. Ở đây: dọn cache của profile trước khi mở, thử lại khi Chrome
không trả lời, và đổi lỗi thành mã thoát để pipeline.py in FAILED.

Không import nodriver: test chạy được ở CI.
"""

import asyncio
import inspect
import shutil
from pathlib import Path

START_ATTEMPTS = 3
RETRY_PAUSES = (5, 15)  # giây chờ trước lần thử 2 và 3

LOCK_FILES = ("SingletonLock", "SingletonCookie", "SingletonSocket")
# Chỉ cache. Cookie, Local Storage, Preferences giữ nguyên: đó là trạng thái đã qua Cloudflare.
CACHE_DIRS = (
    "Default/Cache",
    "Default/Code Cache",
    "Default/GPUCache",
    "Default/DawnGraphiteCache",
    "Default/DawnWebGPUCache",
    "GrShaderCache",
    "ShaderCache",
    "GraphiteDawnCache",
)


def clear_profile(profile_dir) -> None:
    """Tạo profile nếu thiếu, xoá khoá Singleton* do container trước để lại và các thư mục cache."""
    root = Path(profile_dir)
    root.mkdir(parents=True, exist_ok=True)
    for name in LOCK_FILES:
        p = root / name
        if p.exists() or p.is_symlink():
            p.unlink(missing_ok=True)
    for rel in CACHE_DIRS:
        shutil.rmtree(root / rel, ignore_errors=True)


def _log(msg):
    print(msg, flush=True)


async def start_with_retry(start, cleanup, *, sleep=asyncio.sleep, log=_log):
    """Gọi `await start()`; lỗi thì `cleanup()` (dừng Chrome dở, xoá khoá), chờ rồi thử lại."""
    for attempt in range(1, START_ATTEMPTS + 1):
        try:
            return await start()
        except Exception as exc:
            # Chrome dở dang vẫn chạy và giữ profile: dừng hẳn trước khi thử lại hoặc bỏ cuộc
            done = cleanup()
            if inspect.isawaitable(done):
                await done
            if attempt == START_ATTEMPTS:
                raise
            pause = RETRY_PAUSES[attempt - 1]
            reason = " ".join(str(exc).split())[:80]
            log(f"[!] Chrome chưa lên (lần {attempt}/{START_ATTEMPTS}): {reason}; thử lại sau {pause}s")
            await sleep(pause)
    raise AssertionError("unreachable")


def crawl_exit_code(error) -> int:
    """Lượt crawl có lỗi (trình duyệt không lên, listing dừng giữa chừng) thì thoát 1."""
    return 1 if error else 0


async def stop_unconnected(registered, profile_dir, timeout=10.0) -> None:
    """Dừng hẳn các Browser nodriver đã mở Chrome mà chưa kết nối được (info rỗng).

    nodriver 0.50.99 để Chrome đó chạy tiếp, và `stop()` chỉ gửi SIGTERM rồi trả về.
    Lần thử sau mở cùng profile khi Chrome cũ chưa thoát sẽ bị Chrome cũ giữ profile,
    nên ở đây chờ tiến trình thoát, quá `timeout` thì kill.
    """
    for browser in list(registered):
        if getattr(browser, "info", None):
            continue
        cfg = getattr(browser, "config", None)
        if cfg is not None and str(getattr(cfg, "user_data_dir", "")) != str(profile_dir):
            continue
        proc = getattr(browser, "_process", None)
        try:
            browser.stop()
        except Exception:  # noqa: BLE001, S110 - process có thể đã chết
            pass
        if proc is not None:
            try:
                await asyncio.wait_for(proc.wait(), timeout)
            except TimeoutError:
                proc.kill()
                await proc.wait()
        registered.discard(browser)
