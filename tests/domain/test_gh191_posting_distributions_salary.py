"""AD-7, AD-17, AD-5 — thước đo `salary` của `stat_posting_distributions` (#191, DEC-10 #136; hàm thuần)."""

from datetime import date, timedelta

from haido_core.domain.aggregate import ANY_YEARS, CellRow
from haido_core.domain.population import NATIONWIDE, CountedPosting
from haido_core.domain.posting_distributions import (
    SALARY,
    SKILL_COUNT,
    aggregate_posting_distributions,
)

DAY = date(2026, 11, 3)
GROUPS = {"entry": ("intern", "fresher", "junior")}
TR = 1_000_000


def _p(cluster: str, level: str, *salaries: int, role: str = "backend", seen: date = DAY) -> CountedPosting:
    """Một tin (hoặc phần tin của cụm) khớp ô `level`; `salaries` là lương đã giải của các tin thành viên."""
    return CountedPosting(cluster, seen, role, "ha_noi", level, salaries=tuple(salaries))


def _cell(level: str, n: int, *, role: str = "backend") -> CellRow:
    return CellRow(role=role, seniority=level, years=ANY_YEARS, scope=NATIONWIDE, n=n, seniority_mix={}, years_unstated=0)


def _run(postings: list[CountedPosting], cells: list[CellRow]):
    return aggregate_posting_distributions(DAY, postings, cells, skills=("java",), window_days=60, level_groups=GROUPS)


def _salary(rows, level: str = "junior", role: str = "backend") -> dict[float, int]:
    return {r.value: r.n for r in rows if r.measure == SALARY and r.seniority == level and r.role == role}


def test_ad7_gh191_moi_cum_mot_gia_tri_la_trung_vi_cua_thanh_vien_co_luong() -> None:
    rows = _run(
        [_p("a", "junior", 10 * TR, 20 * TR, 30 * TR), _p("b", "junior", 15 * TR), _p("c", "junior", 40 * TR)],
        [_cell("junior", 3)],
    )
    assert _salary(rows) == {15 * TR: 1, 20 * TR: 1, 40 * TR: 1}


def test_ad7_gh191_so_thanh_vien_chan_lay_trung_vi_duoi_de_tat_dinh() -> None:
    rows = _run([_p("a", "junior", 10 * TR, 20 * TR), _p("b", "junior", 40 * TR, 10 * TR, 30 * TR, 20 * TR)], [_cell("junior", 2)])
    assert _salary(rows) == {10 * TR: 1, 20 * TR: 1}  # (10,20) -> 10; (10,20,30,40) -> 20


def test_ad7_gh191_cum_nhieu_phan_cung_cum_gop_gia_tri_truoc_khi_lay_trung_vi() -> None:
    rows = _run([_p("a", "junior", 10 * TR), _p("a", "junior", 30 * TR), _p("a", "junior", 20 * TR)], [_cell("junior", 1)])
    assert _salary(rows) == {20 * TR: 1}  # một cụm, một giá trị


def test_ad7_gh191_chi_thanh_vien_trong_o_gop_gia_tri() -> None:
    postings = [_p("a", "junior", 10 * TR), _p("a", "senior", 90 * TR)]
    rows = _run(postings, [_cell("junior", 1), _cell("senior", 1), _cell("all", 1)])
    assert _salary(rows, "junior") == {10 * TR: 1}
    assert _salary(rows, "senior") == {90 * TR: 1}
    assert _salary(rows, "all") == {10 * TR: 1}  # ô mọi cấp: cả hai thành viên, trung vị dưới của (10, 90) là 10


def test_ad7_gh191_cum_khong_co_gia_tri_bi_bo_va_tong_la_so_cum_ghi_luong() -> None:
    postings = [_p("a", "junior", 10 * TR), _p("b", "junior"), _p("c", "junior"), _p("d", "junior", 20 * TR)]
    rows = _run(postings, [_cell("junior", 4)])
    hist = _salary(rows)
    assert sum(hist.values()) == 2  # X của "X/30": cụm ghi lương, không phải số cụm của ô (4)
    assert sum(r.n for r in rows if r.measure == SKILL_COUNT) == 0  # chưa quét kỹ năng: thước khác không bị ảnh hưởng


def test_ad7_gh191_o_nhom_entry_gop_cac_cap_thanh_vien() -> None:
    postings = [_p("a", "intern", 8 * TR), _p("b", "fresher", 10 * TR), _p("c", "junior", 12 * TR), _p("d", "mid", 30 * TR)]
    rows = _run(postings, [_cell("entry", 3)])
    assert _salary(rows, "entry") == {8 * TR: 1, 10 * TR: 1, 12 * TR: 1}


def test_ad7_gh191_tin_ngoai_cua_so_khong_gop_luong() -> None:
    postings = [_p("a", "junior", 10 * TR), _p("b", "junior", 99 * TR, seen=DAY - timedelta(days=60))]
    rows = _run(postings, [_cell("junior", 1)])
    assert _salary(rows) == {10 * TR: 1}


def test_ad7_gh191_ham_thuan_xep_gia_tri_tang_dan_va_khong_phu_thuoc_thu_tu_dau_vao() -> None:
    postings = [_p("a", "junior", 30 * TR), _p("b", "junior", 10 * TR), _p("c", "junior", 20 * TR)]
    one = _run(postings, [_cell("junior", 3)])
    two = _run(list(reversed(postings)), [_cell("junior", 3)])
    assert one == two
    assert [r.value for r in one if r.measure == SALARY] == [10 * TR, 20 * TR, 30 * TR]
