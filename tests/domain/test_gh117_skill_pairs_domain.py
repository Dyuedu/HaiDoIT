"""AD-5, AD-17 — cặp kỹ năng đi cùng nhau của ô entry (#185, #117): hợp theo cụm, mẫu số là cụm đã quét, ngưỡng mẫu."""

from datetime import date

import pytest

from haido_core.domain.aggregate import ANY_YEARS, CellRow
from haido_core.domain.display_policy import MeasureKind
from haido_core.domain.envelope import SKILL_COUNT, sample_n
from haido_core.domain.population import NATIONWIDE, CountedPosting
from haido_core.domain.skill_pairs import aggregate_skill_pairs
from haido_core.domain.skill_rates import aggregate_skill_rates

DAY = date(2026, 11, 3)
GROUPS = {"entry": ("intern", "fresher", "junior")}
VOCAB = ("java", "sql", "git", "docker")


def _p(cluster: str, role: str, level: str, skills: set[str] | None, *, seen: date = DAY) -> CountedPosting:
    return CountedPosting(cluster, seen, role, "ha_noi", level, skills=None if skills is None else frozenset(skills))


def _cell(role: str, level: str, n: int) -> CellRow:
    return CellRow(role=role, seniority=level, years=ANY_YEARS, scope=NATIONWIDE, n=n, seniority_mix={}, years_unstated=0)


def _run(postings: list[CountedPosting], cells: list[CellRow], *, min_sample: int = 1):
    return aggregate_skill_pairs(
        DAY, postings, cells, skills=VOCAB, window_days=60, level_groups=GROUPS, min_sample=min_sample, vocab_version="v1"
    )


def test_ad5_gh117_dem_cum_co_ca_hai_ky_nang_va_chia_cho_cum_da_quet() -> None:
    postings = [
        _p("a", "backend", "junior", {"java", "sql"}),
        _p("b", "backend", "fresher", {"java", "sql", "git"}),
        _p("c", "backend", "intern", {"java"}),
        _p("d", "backend", "junior", set()),  # đã quét, không thấy gì: vào mẫu số
        _p("e", "backend", "junior", None),  # chưa quét: không vào mẫu số
    ]
    rows = _run(postings, [_cell("backend", "entry", 5)])
    got = {(r.skill_a, r.skill_b): (r.n_both, r.n_scanned) for r in rows}
    assert got == {("java", "sql"): (2, 4), ("git", "java"): (1, 4), ("git", "sql"): (1, 4)}
    assert all(r.role == "backend" and r.vocab_version == "v1" for r in rows)


def test_ad5_gh117_quy_tac_hop_trong_cum_hai_tin_gop_lai_moi_co_du_cap() -> None:
    postings = [
        _p("c1", "backend", "junior", {"java"}),
        _p("c1", "backend", "junior", {"sql"}),  # cùng cụm: hợp là {java, sql}, đếm một lần
        _p("c2", "backend", "junior", {"java", "sql"}),
    ]
    rows = _run(postings, [_cell("backend", "entry", 2)])
    assert [(r.skill_a, r.skill_b, r.n_both, r.n_scanned) for r in rows] == [("java", "sql", 2, 2)]


def test_ad5_gh117_cap_theo_ma_a_nho_hon_b_va_chi_ma_trong_tu_vung() -> None:
    postings = [_p("a", "backend", "junior", {"sql", "java", "khong_co_trong_tu_vung"})]
    rows = _run(postings, [_cell("backend", "entry", 1)])
    assert [(r.skill_a, r.skill_b) for r in rows] == [("java", "sql")]
    assert all(r.skill_a < r.skill_b for r in rows)


def test_ad5_gh117_luu_thua_chi_cap_co_it_nhat_mot_cum_va_khong_co_cap_thi_khong_hang() -> None:
    postings = [_p("a", "backend", "junior", {"java"}), _p("b", "backend", "junior", {"sql"})]
    assert _run(postings, [_cell("backend", "entry", 2)]) == ()
    rows = _run(postings + [_p("c", "backend", "junior", {"java", "docker"})], [_cell("backend", "entry", 3)])
    assert all(r.n_both >= 1 for r in rows) and [(r.skill_a, r.skill_b) for r in rows] == [("docker", "java")]


def test_ad5_gh117_chi_nhom_entry_khong_dem_cum_cap_khac() -> None:
    postings = [
        _p("a", "backend", "junior", {"java", "sql"}),
        _p("b", "backend", "senior", {"java", "sql"}),
    ]
    rows = _run(postings, [_cell("backend", "entry", 1), _cell("backend", "senior", 1), _cell("backend", "all", 2)])
    assert [(r.n_both, r.n_scanned) for r in rows] == [(1, 1)]


def test_ad5_gh117_vai_tro_all_khong_co_hang() -> None:
    postings = [_p("a", "backend", "junior", {"java", "sql"})]
    rows = _run(postings, [_cell("all", "entry", 1), _cell("backend", "entry", 1)])
    assert {r.role for r in rows} == {"backend"}


def test_ad17_gh117_vai_tro_duoi_min_sample_khong_co_hang_nao() -> None:
    postings = [_p(f"c{i}", "qa", "junior", {"java", "sql"}) for i in range(29)]
    assert _run(postings, [_cell("qa", "entry", 29)], min_sample=30) == ()
    postings.append(_p("c29", "qa", "junior", {"java", "sql"}))
    rows = _run(postings, [_cell("qa", "entry", 30)], min_sample=30)
    assert [(r.skill_a, r.skill_b, r.n_both, r.n_scanned) for r in rows] == [("java", "sql", 30, 30)]


def test_ad17_gh117_nguong_tinh_tren_cum_da_quet_khong_tren_n_cua_o() -> None:
    postings = [_p(f"c{i}", "qa", "junior", {"java", "sql"}) for i in range(20)]
    postings += [_p(f"u{i}", "qa", "junior", None) for i in range(20)]  # 40 cụm trong ô nhưng chỉ 20 đã quét
    assert _run(postings, [_cell("qa", "entry", 40)], min_sample=30) == ()


def test_ad5_gh117_n_cua_o_lech_so_cum_dem_lai_la_value_error() -> None:
    postings = [_p("a", "backend", "junior", {"java", "sql"})]
    with pytest.raises(ValueError, match="không khớp"):
        _run(postings, [_cell("backend", "entry", 2)])


def test_ad5_gh117_mau_so_bang_n_scanned_cua_skill_rates_cung_o() -> None:
    postings = [
        _p("a", "backend", "junior", {"java", "sql"}),
        _p("b", "backend", "fresher", None),
        _p("c", "backend", "intern", {"git", "java"}),
    ]
    cells = [_cell("backend", "entry", 3)]
    rates = aggregate_skill_rates(DAY, postings, cells, skills=VOCAB, window_days=60, level_groups=GROUPS, vocab_version="v1")
    pairs = _run(postings, cells)
    assert {r.n_scanned for r in pairs} == {r.n_scanned for r in rates} == {2}


def test_ad17_gh117_pair_share_co_mau_so_la_skill_count() -> None:
    assert MeasureKind.PAIR_SHARE.value == "pair_share"
    assert sample_n(MeasureKind.PAIR_SHARE, 95, {SKILL_COUNT: 89}) == 89
    assert sample_n(MeasureKind.PAIR_SHARE, 95, {}) == 95


def test_ad5_gh117_thu_tu_a_b_la_thu_tu_diem_ma_khong_theo_locale() -> None:
    """`_` đứng trước `a` theo điểm mã: ("ab_testing", "abap"); bảng kiểm bằng `COLLATE "C"` nên khớp thứ tự này."""
    postings = [_p("a", "backend", "junior", {"abap", "ab_testing"})]
    rows = aggregate_skill_pairs(
        DAY, postings, [_cell("backend", "entry", 1)], skills=("abap", "ab_testing"), window_days=60,
        level_groups=GROUPS, min_sample=1, vocab_version="v1",
    )
    assert [(r.skill_a, r.skill_b) for r in rows] == [("ab_testing", "abap")]
