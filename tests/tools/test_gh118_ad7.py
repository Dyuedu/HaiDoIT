"""AD-7 cho #118 — số của thang cấp bậc chỉ được đọc từ stat_*; đường đọc không tính gộp trong SQL, không đọc bảng tin."""

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
READ_PATH = ("level_ladder", "_ladder_cell", "_ladder_rates", "_ladder_scanned", "_ladder_salary")  # #191: thêm đọc phân bố lương
BANNED_TABLES = re.compile(r"\b(job_postings|job_posting_facts|job_observations|job_clusters)\b")
AGGREGATE = re.compile(r"(?i)func\.(max|min|sum|avg|count)|group_by|\bhaving\b")


def _functions(path: str) -> dict[str, str]:
    source = (ROOT / path).read_text(encoding="utf-8")
    return {n.name: ast.get_source_segment(source, n) or "" for n in ast.walk(ast.parse(source)) if isinstance(n, ast.FunctionDef)}


def test_ad7_gh118_duong_doc_thang_khong_dung_max_min_sum_avg_count_hay_group_by() -> None:
    funcs = _functions("haido_api/stat_market.py")
    assert set(READ_PATH) <= set(funcs)
    for name in READ_PATH:
        assert not AGGREGATE.search(funcs[name]), name


def test_ad7_gh118_duong_doc_thang_khong_nhac_bang_tin() -> None:
    funcs = _functions("haido_api/stat_market.py")
    for name in READ_PATH:
        assert not BANNED_TABLES.search(funcs[name]), name


def test_ad7_gh118_builder_khong_import_bang_hay_ket_noi() -> None:
    text = (ROOT / "haido_api" / "level_ladder.py").read_text(encoding="utf-8")
    assert not re.search(r"sqlalchemy|haido_core\.db|\bconn(ection)?\b", text)
    assert not BANNED_TABLES.search(text)


def test_ad7_gh191_duong_doc_luong_chi_doc_stat_posting_distributions_va_tinh_phan_vi_o_python() -> None:
    funcs = _functions("haido_api/stat_market.py")
    assert "stat_posting_distributions" in funcs["_ladder_salary"]
    assert not BANNED_TABLES.search(funcs["_ladder_salary"])
    text = (ROOT / "haido_api" / "level_ladder.py").read_text(encoding="utf-8")
    assert not re.search(r"(?i)percentile_cont|\bmedian\(|func\.", text)
