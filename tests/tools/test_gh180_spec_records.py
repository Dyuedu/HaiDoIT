"""#180: ghi chú trong `specs/*/tdd.md` không được viết "xanh" khi chưa kèm số lần chạy thật."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLAIM = "Kiểm lại bằng `uv run pytest -q` xanh."


def test_gh180_tdd_khong_con_dong_xanh_khong_kem_so_dem() -> None:
    offenders = [p.relative_to(ROOT).as_posix() for p in (ROOT / "specs").glob("*/tdd.md") if CLAIM in p.read_text(encoding="utf-8")]
    assert offenders == []
