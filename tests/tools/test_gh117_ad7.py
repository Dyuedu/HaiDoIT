"""AD-7 cho #117 — số đếm cặp kỹ năng chỉ được tính ở bước aggregate; API chỉ một file đọc bảng, không GROUP BY."""

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TABLE = re.compile(r"\bstat_skill_pairs\b")
IMPORT = re.compile(r"import[^\n]*stat_skill_pairs|^\s+stat_skill_pairs,", re.MULTILINE)


def _mentions(folder: str) -> set[str]:
    return {p.relative_to(ROOT).as_posix() for p in (ROOT / folder).rglob("*.py") if TABLE.search(p.read_text(encoding="utf-8"))}


def test_ad7_gh117_chi_kho_va_migration_dung_bang_trong_haido_core() -> None:
    importing = {
        p.relative_to(ROOT).as_posix() for p in (ROOT / "haido_core").rglob("*.py") if IMPORT.search(p.read_text(encoding="utf-8"))
    }
    assert importing == {"haido_core/db/snapshot_store.py"}
    assert _mentions("haido_core") >= {
        "haido_core/db/tables.py",
        "haido_core/db/snapshot_store.py",
        "haido_core/db/migrations/versions/0017_haido_skill_pairs.py",
    }


def test_ad7_gh117_api_chi_mot_file_doc_bang_va_khong_co_group_by_hay_count() -> None:
    assert _mentions("haido_api") == {"haido_api/stat_market.py"}
    text = (ROOT / "haido_api" / "stat_market.py").read_text(encoding="utf-8")
    for m in TABLE.finditer(text):
        window = text[max(0, m.start() - 200) : m.end() + 200]
        assert not re.search(r"(?i)\b(group_by|func\.(sum|count|avg))\b", window)


READ_PATH = ("skill_pairs", "_pair_rows", "_entry_scanned", "_has_skill_pairs", "_entry_has_enough", "_skill_pairs_snapshot")


def test_ad7_gh117_duong_doc_cap_khong_dung_max_min_sum_avg_count_hay_group_by() -> None:
    """Đường đọc cặp chỉ chọn cột đã ghi: không MAX/MIN/SUM/AVG/COUNT, không GROUP BY (mọi hàng của ô cùng `n_scanned`)."""
    source = (ROOT / "haido_api" / "stat_market.py").read_text(encoding="utf-8")
    funcs = {n.name: ast.get_source_segment(source, n) or "" for n in ast.walk(ast.parse(source)) if isinstance(n, ast.FunctionDef)}
    assert {"skill_pairs", "_pair_rows", "_entry_scanned"} <= set(funcs)
    for name in READ_PATH:
        body = funcs.get(name, "")
        assert not re.search(r"(?i)func\.(max|min|sum|avg|count)|group_by", body), name
