"""#363 — lượt đêm ghi bronze sau ingest; bronze hỏng không làm hỏng nhịp một."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DAILY = ROOT / "deploy" / "daily.sh"
REQS = ROOT / "scraper" / "requirements-vps.txt"
CI = ROOT / ".github" / "workflows" / "ci.yml"


def test_gh363_bronze_chay_sau_ingest_va_sau_khi_chot_beat_one() -> None:
    text = DAILY.read_text(encoding="utf-8")
    ingest = text.index("run pipeline.py redact && run pipeline.py ingest")
    beat_one = text.index("BEAT_ONE=$?")
    bronze = text.index("run pipeline.py bronze")
    assert ingest < beat_one < bronze


def test_gh363_bronze_hong_chi_ghi_log() -> None:
    line = next(
        line for line in DAILY.read_text(encoding="utf-8").splitlines() if "run pipeline.py bronze" in line
    )
    assert "||" in line
    assert "BEAT_ONE" not in line


def test_gh363_pyarrow_trong_image_va_duckdb_trong_ci() -> None:
    assert "pyarrow" in REQS.read_text(encoding="utf-8")
    assert "duckdb" in CI.read_text(encoding="utf-8")
