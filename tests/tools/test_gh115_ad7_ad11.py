"""AD-7, AD-11 cho #115 — số đếm ngoại ngữ chỉ được tính ở bước aggregate; kho không có văn bản JD."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TABLE = re.compile(r"\bstat_language_shares\b")
ALLOWED_WRITE = {
    "haido_core/db/tables.py",
    "haido_core/db/snapshot_store.py",
    "haido_core/db/migrations/versions/0012_haido_language_shares.py",
}
ALLOWED_READ = {"haido_api/stat_market.py"}


def _mentions(folder: str) -> set[str]:
    return {
        p.relative_to(ROOT).as_posix()
        for p in (ROOT / folder).rglob("*.py")
        if TABLE.search(p.read_text(encoding="utf-8"))
    }


IMPORT = re.compile(r"import[^\n]*stat_language_shares|^\s+stat_language_shares,", re.MULTILINE)


def test_gh115_ad7_chi_kho_va_migration_dung_bang_trong_haido_core() -> None:
    """Chỗ khác (docstring của envelope, của bước aggregate) chỉ nhắc tên bằng chữ, không import bảng."""
    importing = {
        p.relative_to(ROOT).as_posix()
        for p in (ROOT / "haido_core").rglob("*.py")
        if IMPORT.search(p.read_text(encoding="utf-8"))
    }
    assert importing == {"haido_core/db/snapshot_store.py"}
    assert _mentions("haido_core") >= ALLOWED_WRITE


def test_gh115_ad7_api_chi_mot_file_doc_bang_va_khong_co_group_by_hay_count() -> None:
    assert _mentions("haido_api") == ALLOWED_READ
    text = (ROOT / "haido_api" / "stat_market.py").read_text(encoding="utf-8")
    for m in TABLE.finditer(text):
        window = text[max(0, m.start() - 200) : m.end() + 200]
        assert not re.search(r"(?i)\b(group_by|func\.(sum|count|avg))\b", window)


def test_gh115_ad7_api_khong_goi_bo_phan_loai_ngoai_ngu() -> None:
    offenders = [
        p.relative_to(ROOT).as_posix()
        for p in (ROOT / "haido_api").rglob("*.py")
        if re.search(r"classify_languages|LanguageRules", p.read_text(encoding="utf-8"))
    ]
    assert offenders == []


def test_gh115_ad11_cot_languages_chi_nhan_ma_ngon_ngu_va_muc_khong_co_cot_van_ban() -> None:
    from haido_core.db.tables import job_posting_facts, stat_language_shares

    assert "languages" in job_posting_facts.c
    forbidden = {"text", "description", "body", "content", "raw"}
    assert not (forbidden & set(job_posting_facts.c.keys()))
    assert not (forbidden & set(stat_language_shares.c.keys()))
