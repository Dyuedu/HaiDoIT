"""#400 — `pipeline.py crawl --strict` thoát 1 khi một nguồn hỏng, để task Airflow đỏ và thử lại."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pipeline  # noqa: E402


def _main(monkeypatch, ok: bool, *args: str) -> None:
    monkeypatch.setattr(pipeline, "run_crawler", lambda name, cfg, extra: ok)
    monkeypatch.setattr(pipeline, "count_raw", dict)
    monkeypatch.setattr(sys, "argv", ["pipeline.py", "crawl", "--sources", "zalo", *args])
    pipeline.main()


def test_gh400_strict_nguon_hong_thi_thoat_1(monkeypatch) -> None:
    with pytest.raises(SystemExit) as exc:
        _main(monkeypatch, False, "--strict")
    assert exc.value.code == 1


def test_gh400_strict_nguon_on_thi_khong_thoat(monkeypatch) -> None:
    _main(monkeypatch, True, "--strict")


def test_gh400_khong_strict_giu_hanh_vi_cu(monkeypatch) -> None:
    _main(monkeypatch, False)
