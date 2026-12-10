"""AD-7, AD-17, #125 (#240, #241) — phân bố số năm và số kỹ năng của ô, tính ở bước tổng hợp (hàm thuần)."""

from datetime import date, timedelta

import pytest

from haido_core.domain.aggregate import ANY_YEARS, CellRow
from haido_core.domain.population import NATIONWIDE, CountedPosting
from haido_core.domain.posting_distributions import (
    EXPERIENCE_YEARS,
    MEASURES,
    SALARY,
    SKILL_COUNT,
    aggregate_posting_distributions,
)
from haido_core.domain.skill_rates import aggregate_skill_rates

DAY = date(2026, 11, 3)
GROUPS = {"entry": ("intern", "fresher", "junior")}
VOCAB = ("java", "sql", "git", "docker")


def _p(
    cluster: str, level: str, skills: set[str] | None, years: float | None = None, *, role: str = "backend", seen: date = DAY
) -> CountedPosting:
    return CountedPosting(
        cluster, seen, role, "ha_noi", level, years_min=years, skills=None if skills is None else frozenset(skills)
    )


def _cell(level: str, n: int, *, role: str = "backend", years: str = ANY_YEARS, scope: str = NATIONWIDE) -> CellRow:
    return CellRow(role=role, seniority=level, years=years, scope=scope, n=n, seniority_mix={}, years_unstated=0)


def _run(postings: list[CountedPosting], cells: list[CellRow]):
    return aggregate_posting_distributions(DAY, postings, cells, skills=VOCAB, window_days=60, level_groups=GROUPS)


def _hist(rows, measure: str, *, level: str = "junior", role: str = "backend") -> dict[float, int]:
    return {r.value: r.n for r in rows if r.measure == measure and r.seniority == level and r.role == role}


def test_gh125_thuoc_do_trung_khoa_n_by_measure_cua_schema() -> None:
    assert (EXPERIENCE_YEARS, SKILL_COUNT, SALARY) == ("experience_years", "skill_count", "salary")
    assert MEASURES == (EXPERIENCE_YEARS, SKILL_COUNT, SALARY)


def test_gh240_so_nam_cua_cum_va_so_ky_nang_cua_cum_da_quet() -> None:
    postings = [
        _p("a", "junior", {"java", "sql"}, 1.0),
        _p("b", "junior", {"java", "sql", "git"}, 1.0),
        _p("c", "junior", set(), 2.0),  # đã quét, không thấy mã nào: số kỹ năng 0
        _p("d", "junior", None, None),  # chưa quét, không ghi số năm: không vào phân bố nào
        _p("e", "junior", {"docker"}, None),  # không ghi số năm: chỉ vào số kỹ năng
    ]
    rows = _run(postings, [_cell("junior", 5)])
    assert _hist(rows, EXPERIENCE_YEARS) == {1.0: 2, 2.0: 1}
    assert _hist(rows, SKILL_COUNT) == {0.0: 1, 1.0: 1, 2.0: 1, 3.0: 1}
    assert _hist(rows, SALARY) == {}  # tin không mang lương đã giải (#191 làm có lương: xem test_gh191_posting_distributions_salary.py)


def test_gh240_so_ky_nang_la_hop_trong_cum_va_chi_ma_trong_tu_vung() -> None:
    postings = [
        _p("c1", "junior", {"java", "khong_co_trong_tu_vung"}, 1.0),
        _p("c1", "junior", {"sql", "java"}, 3.0),  # cùng cụm: hợp {java, sql}, đếm một lần
    ]
    rows = _run(postings, [_cell("junior", 1)])
    assert _hist(rows, SKILL_COUNT) == {2.0: 1}
    assert _hist(rows, EXPERIENCE_YEARS) == {1.0: 1}  # một cụm một giá trị: số năm nhỏ nhất của tin khớp ô


def test_ad17_gh240_tong_so_ky_nang_bang_n_scanned_cua_skill_rates_o_moi_o() -> None:
    postings = [
        _p("a", "junior", {"java"}, 0.0),
        _p("b", "fresher", {"sql", "git"}, 1.0),
        _p("c", "intern", None, 0.0),
        _p("d", "senior", {"java", "docker"}, 5.0),
        _p("e", "junior", set(), None, role="qa"),
    ]
    cells = [
        _cell("all", 4),
        _cell("entry", 3),
        _cell("junior", 1),
        _cell("fresher", 1),
        _cell("intern", 1),
        _cell("senior", 1),
        _cell("all", 1, role="qa"),
        _cell("junior", 1, role="qa"),
    ]
    rows = _run(postings, cells)
    rates = aggregate_skill_rates(DAY, postings, cells, skills=VOCAB, window_days=60, level_groups=GROUPS, vocab_version="v")
    scanned = {(r.role, r.seniority): r.n_scanned for r in rates}
    for (role, level), n_scanned in scanned.items():
        assert sum(_hist(rows, SKILL_COUNT, level=level, role=role).values()) == n_scanned, (role, level)
    assert _hist(rows, EXPERIENCE_YEARS, level="entry") == {0.0: 2, 1.0: 1}
    assert _hist(rows, EXPERIENCE_YEARS, level="all") == {0.0: 2, 1.0: 1, 5.0: 1}


def test_gh240_chi_o_toan_quoc_so_nam_any_va_bo_tin_ngoai_cua_so() -> None:
    old = DAY - timedelta(days=60)
    postings = [_p("a", "junior", {"java"}, 1.0), _p("b", "junior", {"java"}, 2.0, seen=old)]
    cells = [_cell("junior", 1), _cell("junior", 1, years="1"), _cell("junior", 1, scope="ha_noi")]
    rows = _run(postings, cells)
    assert {(r.years, r.scope) for r in rows} == {(ANY_YEARS, NATIONWIDE)}
    assert _hist(rows, EXPERIENCE_YEARS) == {1.0: 1}


def test_gh240_n_cua_o_lech_dem_lai_la_valueerror() -> None:
    with pytest.raises(ValueError, match="không khớp"):
        _run([_p("a", "junior", {"java"}, 1.0)], [_cell("junior", 2)])


def test_gh240_thua_khong_co_hang_0_va_thu_tu_on_dinh_bat_ke_thu_tu_dau_vao() -> None:
    postings = [_p(c, "junior", {"java"} if i % 2 else {"java", "sql"}, float(i % 3)) for i, c in enumerate("abcdefg")]
    cells = [_cell("junior", 7), _cell("all", 7)]
    rows = _run(postings, cells)
    assert all(r.n >= 1 for r in rows)
    assert _run(list(reversed(postings)), cells) == rows
    keys = [(r.role, r.seniority, MEASURES.index(r.measure), r.value) for r in rows]
    cell_order = {("backend", "junior"): 0, ("backend", "all"): 1}
    assert sorted(keys, key=lambda k: (cell_order[(k[0], k[1])], k[2], k[3])) == keys
