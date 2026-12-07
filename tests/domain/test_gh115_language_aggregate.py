"""AD-5, AD-17 — tỷ trọng ngoại ngữ của ô entry (#177, #115) và cách chia phần trăm cộng đúng 100."""

from datetime import date

import pytest

from haido_core.domain.aggregate import ANY_YEARS, CellRow
from haido_core.domain.language_shares import (
    aggregate_language_shares,
    apportion_percent,
    share_values,
)
from haido_core.domain.population import NATIONWIDE, CountedPosting

DAY = date(2026, 11, 3)


def _p(cluster: str, role: str, level: str, langs: dict[str, str] | None, *, seen: date = DAY) -> CountedPosting:
    return CountedPosting(
        cluster, seen, role, "ha_noi", level, languages=None if langs is None else tuple(sorted(langs.items()))
    )


def _cell(role: str, level: str, n: int) -> CellRow:
    return CellRow(role=role, seniority=level, years=ANY_YEARS, scope=NATIONWIDE, n=n, seniority_mix={}, years_unstated=0)


GROUPS = {"entry": ("intern", "fresher", "junior")}


def test_ad7_gh177_dem_bat_buoc_diem_cong_va_cum_chua_quet() -> None:
    postings = [
        _p("a", "backend", "junior", {"english": "required", "japanese": "absent"}),
        _p("b", "backend", "fresher", {"english": "plus", "japanese": "plus"}),
        _p("c", "backend", "intern", {"english": "absent", "japanese": "absent"}),
        _p("d", "backend", "junior", None),  # chưa có languages: không vào mẫu số
        _p("e", "backend", "senior", {"english": "required", "japanese": "required"}),  # không phải entry
    ]
    rows = aggregate_language_shares(
        DAY, postings, [_cell("backend", "entry", 4), _cell("backend", "all", 5)], languages=("english", "japanese"),
        window_days=60, level_groups=GROUPS,
    )
    by_lang = {r.language: r for r in rows}
    assert set(by_lang) == {"english", "japanese"}
    assert all(r.role == "backend" for r in rows)  # chỉ ô entry
    assert (by_lang["english"].n_required, by_lang["english"].n_plus, by_lang["english"].n_scanned) == (1, 1, 3)
    assert (by_lang["japanese"].n_required, by_lang["japanese"].n_plus, by_lang["japanese"].n_scanned) == (0, 1, 3)


def test_ad7_gh177_tin_diem_cong_khong_bi_dem_la_bat_buoc() -> None:
    postings = [_p("a", "qa", "junior", {"english": "plus", "japanese": "absent"})]
    [en, _ja] = aggregate_language_shares(
        DAY, postings, [_cell("qa", "entry", 1)], languages=("english", "japanese"), window_days=60, level_groups=GROUPS
    )
    assert (en.n_required, en.n_plus) == (0, 1)


def test_ad7_gh177_cum_nhieu_tin_lay_muc_cao_nhat_va_chi_dem_mot_lan() -> None:
    postings = [
        _p("c1", "backend", "junior", {"english": "plus", "japanese": "absent"}),
        _p("c1", "backend", "junior", {"english": "required", "japanese": "absent"}),
        _p("c1", "backend", "junior", None),
    ]
    [en, _ja] = aggregate_language_shares(
        DAY, postings, [_cell("backend", "entry", 1)], languages=("english", "japanese"), window_days=60, level_groups=GROUPS
    )
    assert (en.n_required, en.n_plus, en.n_scanned) == (1, 0, 1)


def test_gh177_tin_ngoai_cua_so_khong_duoc_dem() -> None:
    old = date(2026, 8, 1)
    postings = [_p("a", "backend", "junior", {"english": "required", "japanese": "absent"}, seen=old)]
    rows = aggregate_language_shares(
        DAY, postings, [_cell("backend", "entry", 0)], languages=("english", "japanese"), window_days=60, level_groups=GROUPS
    )
    assert [(r.n_required, r.n_plus, r.n_scanned) for r in rows] == [(0, 0, 0), (0, 0, 0)]


def test_gh177_n_cua_o_lech_so_dem_lai_thi_tu_choi() -> None:
    postings = [_p("a", "backend", "junior", {"english": "required", "japanese": "absent"})]
    with pytest.raises(ValueError, match="không khớp"):
        aggregate_language_shares(
            DAY, postings, [_cell("backend", "entry", 7)], languages=("english", "japanese"), window_days=60, level_groups=GROUPS
        )


def test_ad17_gh175_chia_phan_tram_cong_dung_100_voi_moi_bo_dem() -> None:
    for required in range(41):
        for plus in range(41 - required):
            absent = 40 - required - plus
            parts = apportion_percent((required, plus, absent))
            assert sum(parts) == 100, (required, plus, absent)
            for part, count in zip(parts, (required, plus, absent), strict=True):
                assert abs(part - count * 100 / 40) < 1, (required, plus, absent)


def test_ad17_gh175_chia_phan_tram_xac_dinh_khi_hoa_nhau() -> None:
    assert apportion_percent((1, 1, 1)) == (34, 33, 33)  # dư 1 đơn vị về dòng đứng trước: bắt buộc, điểm cộng, không nhắc
    assert apportion_percent((0, 0, 30)) == (0, 0, 100)
    assert apportion_percent((30, 0, 0)) == (100, 0, 0)
    assert apportion_percent((1, 2, 0)) == (33, 67, 0)


def test_ad17_gh175_gia_tri_float_cong_dung_1_0_voi_moi_bo_phan_tram() -> None:
    """Cộng thẳng p/100 lệch 1 ulp ở 42 bộ (ví dụ 0,01 + 0,29 + 0,70); `share_values` chỉnh để fsum đúng 1.0."""
    import math

    naive_bad = 0
    for a in range(101):
        for b in range(101 - a):
            parts = (a, b, 100 - a - b)
            naive_bad += math.fsum(p / 100 for p in parts) != 1.0
            values = share_values(parts)
            assert math.fsum(values) == 1.0, parts
            assert all(abs(v - p / 100) < 1e-12 for v, p in zip(values, parts, strict=True)), parts
    assert naive_bad > 0  # nếu bằng 0 thì hàm chỉnh không còn cần


def test_gh175_chia_phan_tram_tu_choi_tong_bang_khong_va_so_am() -> None:
    with pytest.raises(ValueError):
        apportion_percent((0, 0, 0))
    with pytest.raises(ValueError):
        apportion_percent((-1, 2, 3))
