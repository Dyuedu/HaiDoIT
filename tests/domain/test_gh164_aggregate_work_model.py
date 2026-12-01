"""#164 — mỗi ô có số cụm theo kiểu làm việc; bốn số cộng bằng n (AC1); tin không ghi là unstated (AC2)."""

from datetime import date

import pytest

from haido_core.domain.aggregate import aggregate_city_shares
from haido_core.domain.population import CountedPosting

S = date(2026, 11, 12)
CITIES = ("ha_noi", "ho_chi_minh", "unknown")
LEVELS = ("junior", "senior", "unknown")


def _p(i: int, city: str, level: str, wm: str | None = None, role: str = "backend", years: float | None = None):
    extra = {} if wm is None else {"work_model": wm}
    return CountedPosting(f"c{i}", S, role, city, level, years, **extra)


def _run(postings, **kw):
    return aggregate_city_shares(
        S, postings, roles=("backend", "qa"), cities=CITIES, levels=LEVELS, window_days=60,
        level_options=("junior", "senior"), years_options=(1, 3), **kw,
    )


POSTINGS = [
    _p(1, "ha_noi", "junior", "remote"),
    _p(2, "ha_noi", "junior", "hybrid"),
    _p(3, "ha_noi", "senior", "onsite"),
    _p(4, "ho_chi_minh", "junior", "unstated"),
    _p(5, "ho_chi_minh", "senior", "onsite", years=2.0),
    _p(6, "ho_chi_minh", "junior", None),  # mặc định: unstated
    _p(7, "unknown", "junior", "remote", role="qa", years=5.0),
]


def _cell(result, role: str, scope: str, level: str = "all", years: str = "any"):
    [c] = [c for c in result.cells if (c.role, c.scope, c.seniority, c.years) == (role, scope, level, years)]
    return c


def _counts(c) -> tuple[int, int, int, int]:
    return (c.remote_n, c.hybrid_n, c.onsite_n, c.unstated_n)


def test_gh164_moi_o_bon_so_cong_bang_n() -> None:
    result = _run(POSTINGS)
    assert result.cells
    for c in result.cells:
        assert c.remote_n + c.hybrid_n + c.onsite_n + c.unstated_n == c.n, c


def test_gh164_o_thanh_pho_va_toan_quoc_dung() -> None:
    result = _run(POSTINGS)
    assert _counts(_cell(result, "backend", "ha_noi")) == (1, 1, 1, 0)
    assert _counts(_cell(result, "backend", "ho_chi_minh")) == (0, 0, 1, 2)
    assert _counts(_cell(result, "backend", "vn")) == (1, 1, 2, 2)
    assert _counts(_cell(result, "all", "vn")) == (2, 1, 2, 2)
    assert _counts(_cell(result, "qa", "unknown")) == (1, 0, 0, 0)


def test_gh164_o_vai_tro_va_cap_loc() -> None:
    result = _run(POSTINGS)
    assert _counts(_cell(result, "backend", "vn", "junior")) == (1, 1, 0, 2)
    assert _counts(_cell(result, "backend", "vn", "senior")) == (0, 0, 2, 0)
    assert _counts(_cell(result, "backend", "ha_noi", "junior")) == (1, 1, 0, 0)


def test_gh164_o_moc_so_nam_chi_dem_tin_trong_moc() -> None:
    result = _run(POSTINGS)
    # mốc 3 năm: tin có years_min <= 3 (tin 5 năm bị loại)
    assert _counts(_cell(result, "backend", "vn", "all", "3")) == (0, 0, 1, 0)
    assert _counts(_cell(result, "all", "vn", "all", "3")) == (0, 0, 1, 0)


def test_gh164_tin_khong_ghi_kieu_la_unstated_khong_phai_onsite() -> None:
    result = _run([_p(1, "ha_noi", "junior"), _p(2, "ha_noi", "junior", "unstated")])
    assert _counts(_cell(result, "backend", "ha_noi")) == (0, 0, 0, 2)


def test_gh164_o_rong_deu_bang_khong() -> None:
    result = _run([_p(1, "ha_noi", "junior", "remote")])
    assert _counts(_cell(result, "qa", "vn")) == (0, 0, 0, 0)


def test_gh164_ma_kieu_la_la_loi() -> None:
    with pytest.raises(ValueError, match="kiểu làm việc"):
        _run([_p(1, "ha_noi", "junior", "tai_nha")])
