"""#398 — Chrome khởi động chậm: dọn cache profile, thử lại, crawl hỏng thì thoát mã khác 0.

Không cần nodriver: helper nằm ở haido_core.crawl.browser_start.
"""

import asyncio
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from haido_core.crawl import browser_start

CRAWLERS = [ROOT / "haido_core" / "crawl" / "itviec.py", ROOT / "haido_core" / "crawl" / "topcv.py"]


def make_profile(root: Path) -> Path:
    p = root / "profile"
    for d in ("Default/Cache/Cache_Data", "Default/Code Cache/js", "Default/GPUCache",
              "GrShaderCache", "ShaderCache", "Default/Local Storage/leveldb"):
        (p / d).mkdir(parents=True)
        (p / d / "f").write_bytes(b"x" * 10)
    (p / "Default" / "Cookies").write_bytes(b"cookie")
    (p / "Default" / "Preferences").write_text("{}")
    (p / "SingletonLock").symlink_to("old-host-21") if sys.platform != "win32" else (p / "SingletonLock").write_text("")
    return p


def test_gh398_clear_profile_removes_caches_and_locks_keeps_cookies(tmp_path):
    p = make_profile(tmp_path)
    browser_start.clear_profile(p)
    for gone in ("Default/Cache", "Default/Code Cache", "Default/GPUCache", "GrShaderCache",
                 "ShaderCache", "SingletonLock"):
        assert not (p / gone).exists() and not (p / gone).is_symlink(), gone
    assert (p / "Default" / "Cookies").read_bytes() == b"cookie"
    assert (p / "Default" / "Preferences").exists()
    assert (p / "Default" / "Local Storage" / "leveldb" / "f").exists()


def test_gh398_clear_profile_creates_missing_dir(tmp_path):
    p = tmp_path / "new-profile"
    browser_start.clear_profile(p)
    assert p.is_dir()


def run(coro):
    return asyncio.run(coro)


def test_gh398_retry_succeeds_on_second_attempt_and_cleans_once():
    calls, cleaned, slept = [], [], []

    async def start():
        calls.append(1)
        if len(calls) == 1:
            raise Exception("Failed to connect to browser")  # noqa: TRY002 - nodriver ném Exception trần
        return "browser"

    async def sleep(s):
        slept.append(s)

    got = run(browser_start.start_with_retry(start, cleanup=lambda: cleaned.append(1),
                                             sleep=sleep, log=lambda *_: None))
    assert got == "browser"
    assert len(calls) == 2
    assert cleaned == [1]
    assert slept == [browser_start.RETRY_PAUSES[0]]


def test_gh398_retry_gives_up_after_three_attempts_with_growing_pause():
    calls, slept, cleaned = [], [], []

    async def start():
        calls.append(1)
        raise Exception("Failed to connect to browser")  # noqa: TRY002 - nodriver ném Exception trần

    async def sleep(s):
        slept.append(s)

    with pytest.raises(Exception, match="Failed to connect"):
        run(browser_start.start_with_retry(start, cleanup=lambda: cleaned.append(1), sleep=sleep,
                                           log=lambda *_: None))
    assert len(calls) == browser_start.START_ATTEMPTS == 3
    assert cleaned == [1, 1, 1]  # cả lần cuối cũng dừng Chrome dở
    assert slept == list(browser_start.RETRY_PAUSES[:2])
    assert slept[0] < slept[1]


def test_gh398_exit_code_is_non_zero_only_on_error():
    assert browser_start.crawl_exit_code(None) == 0
    assert browser_start.crawl_exit_code("") == 0
    assert browser_start.crawl_exit_code("Exception: Failed to connect to browser") == 1


def test_gh398_retry_awaits_async_cleanup():
    cleaned, calls = [], []

    async def start():
        calls.append(1)
        if len(calls) == 1:
            raise Exception("Failed to connect to browser")  # noqa: TRY002 - nodriver ném Exception trần
        return "browser"

    async def cleanup():
        cleaned.append(1)

    async def sleep(_):
        pass

    assert run(browser_start.start_with_retry(start, cleanup, sleep=sleep, log=lambda *_: None)) == "browser"
    assert cleaned == [1]


class FakeProcess:
    def __init__(self, exits):
        self.exits = exits  # False: không chịu thoát sau SIGTERM
        self.killed = False
        self.waited = False

    async def wait(self):
        if not self.exits and not self.killed:
            await asyncio.sleep(10)
        self.waited = True
        return 0

    def kill(self):
        self.killed = True


class FakeBrowser:
    def __init__(self, info, profile, exits=True):
        self.info = info
        self.config = type("C", (), {"user_data_dir": profile})()
        self.stopped = False
        self._process = FakeProcess(exits)

    def stop(self):
        self.stopped = True
        self._process_was = self._process
        self._process = None  # nodriver 0.50.99 xoá tham chiếu sau khi terminate


def test_gh398_stop_unconnected_only_stops_failed_browser_of_this_profile():
    failed = FakeBrowser(None, "/p/itviec")
    running = FakeBrowser({"Browser": "Chrome"}, "/p/itviec")
    other = FakeBrowser(None, "/p/topcv")
    registered = {failed, running, other}
    run(browser_start.stop_unconnected(registered, "/p/itviec"))
    assert failed.stopped and failed not in registered
    assert failed._process_was.waited  # chờ Chrome thoát hẳn rồi mới thử lại
    assert not running.stopped and running in registered
    assert not other.stopped and other in registered


def test_gh398_stop_unconnected_kills_chrome_that_ignores_sigterm():
    stuck = FakeBrowser(None, "/p/itviec", exits=False)
    run(browser_start.stop_unconnected({stuck}, "/p/itviec", timeout=0.05))
    assert stuck._process_was.killed and stuck._process_was.waited


@pytest.mark.parametrize("path", CRAWLERS, ids=lambda p: p.stem)
def test_gh398_crawlers_use_retry_clean_profile_and_exit_code(path):
    text = path.read_text(encoding="utf-8")
    assert "start_with_retry(" in text
    assert "clear_profile(" in text
    assert re.search(r"sys\.exit\(crawl_exit_code\(", text)
    # Không còn tự xoá Singleton* riêng: clear_profile làm việc đó.
    assert '"SingletonLock", "SingletonCookie"' not in text
