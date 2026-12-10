"""#363 — bronze Parquet. Từ #391 bronze không chạy trong daily.sh nữa mà do Airflow chạy sau
lượt đêm và ghi lên GCS (xem tests/deploy/test_gh391_airflow.py)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REQS = ROOT / "scraper" / "requirements-vps.txt"
CI = ROOT / ".github" / "workflows" / "ci.yml"


def test_gh363_pyarrow_trong_image_va_duckdb_trong_ci() -> None:
    assert "pyarrow" in REQS.read_text(encoding="utf-8")
    assert "duckdb" in CI.read_text(encoding="utf-8")
