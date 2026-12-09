"""AD-5, AD-7, AD-17, AD-22 — lương đăng tuyển theo cấp của `build_level_ladder` (#191, #118 AC4, DEC-10 #136)."""

from datetime import date

import pytest
from pydantic import ValidationError

from haido_api.level_ladder import build_level_ladder, ladder_levels
from haido_api.posting_match import MarketSample, build_market
from haido_api.schemas.posting import PostingFacts, PostingSalary
from haido_core.config import load_rules
from haido_core.domain.envelope import CellMeta

RULES = load_rules()
LEVELS = ladder_levels(RULES)
MIN = RULES.min_sample
TR = 1_000_000
SAL_30 = {8.0 * TR: 10, 12.0 * TR: 10, 20.0 * TR: 10}  # cùng phân bố với test của #125 (P25 8, P75 20)


def _build(salary: dict[str, dict[float, int]], mix: dict[str, int] | None = None):
    mix = mix if mix is not None else {level: 100 for level in LEVELS}
    return build_level_ladder(
        role="backend", levels=LEVELS, n_total=sum(mix.values()), seniority_mix=mix, scanned={}, rates={}, min_sample=MIN, salary=salary
    )


def _pay(data, level: str):
    return next(lv for lv in data.levels if lv.level == level).pay


def _hist(n: int) -> dict[float, int]:
    return {10.0 * TR: n}


@pytest.mark.parametrize(("n", "status"), [(30, "ok"), (29, "not_enough_data"), (31, "ok"), (0, "not_enough_data")])
def test_ad17_gh191_ac1_ac2_luong_ok_tu_30_tin_ghi_luong(n: int, status: str) -> None:
    data, _ = _build({"junior": _hist(n)} if n else {})
    pay = _pay(data, "junior")
    assert pay.status == status
    assert pay.n_stated == n  # X hiện ở CẢ hai trạng thái


def test_ad17_gh191_ac2_chua_du_thi_khong_co_so_nao_thay_the() -> None:
    data, _ = _build({"junior": _hist(29)})
    pay = _pay(data, "junior")
    for stat in (pay.p25, pay.p50, pay.p75):
        assert stat.value is None and stat.display.value == "null_data" and stat.cell_id == "vn.backend.junior"


def test_ad17_gh191_ac1_du_thi_ba_moc_la_stat_phan_vi_hien() -> None:
    data, _ = _build({"mid": SAL_30})
    pay = _pay(data, "mid")
    assert pay.status == "ok" and pay.n_stated == 30
    for stat in (pay.p25, pay.p50, pay.p75):
        assert stat.kind.value == "percentile" and stat.display.value == "shown" and stat.cell_id == "vn.backend.mid"
    assert (pay.p25.value, pay.p50.value, pay.p75.value) == (8 * TR, 12 * TR, 20 * TR)


def test_ad5_gh191_ac1_phan_vi_bang_cach_tinh_cua_market_salary_cua_125_cung_gia_tri() -> None:
    data, _ = _build({"mid": SAL_30})
    pay = _pay(data, "mid")
    cell = CellMeta(
        n=30, fallback_label=None, seniority_mix={}, n_by_measure={"experience_years": 0, "skill_count": 30, "salary": 30},
        insufficient_by_measure={"experience_years": True, "skill_count": False, "salary": False},
    )
    market = build_market(
        cell_id="vn.backend.mid", cell=cell, sample=MarketSample({}, {5.0: 30}, SAL_30),
        facts=PostingFacts(salary=PostingSalary(min=10 * TR, max=15 * TR, currency="vnd", period="month")),
        posting_skills=[], snapshot_date=date(2026, 11, 3), min_sample=MIN, ci_below_n=100, fx=None,
    )
    assert market.salary.low.value == pay.p25.value and market.salary.high.value == pay.p75.value


def test_ad5_gh191_lam_tron_nua_len_den_dong_nhu_125() -> None:
    data, _ = _build({"mid": {10.0 * TR: 15, 10.0 * TR + 1: 15}})
    assert _pay(data, "mid").p50.value == 10 * TR + 1  # 10.000.000,5 làm tròn nửa lên; cùng `_half_up` của #125


def test_ad5_gh191_khong_co_khoang_tin_cay_khong_bootstrap_va_khong_trung_binh() -> None:
    data, _ = _build({"mid": SAL_30})
    assert set(type(_pay(data, "mid")).model_fields) == {"status", "n_stated", "p25", "p50", "p75"}


def test_ad17_gh191_moi_cap_deu_co_pay_ke_ca_cap_khong_co_tin() -> None:
    data, cells = _build({"junior": SAL_30}, mix={"junior": 40})
    assert [lv.level for lv in data.levels] == LEVELS
    assert all(lv.pay is not None for lv in data.levels)
    lead = _pay(data, "lead")
    assert lead.status == "not_enough_data" and lead.n_stated == 0
    assert cells["vn.backend.lead"].n_by_measure == {"skill_count": 0, "salary": 0}


def test_ad17_gh191_meta_o_cap_co_salary_n_by_measure_va_insufficient() -> None:
    _, cells = _build({"junior": _hist(29), "mid": _hist(30)})
    assert cells["vn.backend.junior"].n_by_measure["salary"] == 29
    assert cells["vn.backend.junior"].insufficient_by_measure["salary"] is True
    assert cells["vn.backend.mid"].n_by_measure["salary"] == 30
    assert cells["vn.backend.mid"].insufficient_by_measure["salary"] is False


def test_ad17_gh191_so_tin_ghi_luong_lon_hon_so_tin_cua_cap_la_du_lieu_hong() -> None:
    with pytest.raises(ValueError, match="salary|lương"):
        _build({"junior": _hist(31)}, mix={"junior": 30, "mid": 5})


def test_ad17_gh191_luong_am_hoac_khong_phai_so_dem_la_du_lieu_hong() -> None:
    with pytest.raises(ValueError):
        _build({"junior": {10.0 * TR: -1}})


def test_ad17_gh191_thu_tu_cap_khong_doi_theo_luong_khong_xep_hang_vai_tro_theo_luong() -> None:
    high_first = {"intern": {90.0 * TR: 40}, "junior": {10.0 * TR: 40}, "lead": {50.0 * TR: 40}}
    data, _ = _build(high_first)
    assert [lv.level for lv in data.levels] == LEVELS  # thứ tự của thang, không theo lương


def test_ad17_gh191_ac2_cap_la_trong_luong_bi_bo_khong_lam_hong_thang() -> None:
    data, cells = _build({"principal": _hist(40), "junior": _hist(40)})
    assert _pay(data, "junior").n_stated == 40
    assert "vn.backend.principal" not in cells


def test_ad17_gh191_envelope_bat_pay_khong_khop_meta() -> None:
    """`Envelope` kiểm `pay.n_stated` và `status` với `meta.cells[...].n_by_measure.salary` và ngưỡng."""
    from haido_api.fake_market import FakeMarket
    from haido_api.schemas.market import LevelLadderData
    from haido_core.domain.envelope import Envelope

    good = FakeMarket().level_ladder(role="backend")
    Envelope[LevelLadderData].model_validate(good.model_dump(mode="json"))
    body = good.model_dump(mode="json")
    body["data"]["levels"][2]["pay"]["n_stated"] += 1
    with pytest.raises(ValidationError, match="pay"):
        Envelope[LevelLadderData].model_validate(body)
    body = good.model_dump(mode="json")
    flipped = next(lv for lv in body["data"]["levels"] if lv["pay"]["status"] == "ok")
    flipped["pay"]["status"] = "not_enough_data"
    with pytest.raises(ValidationError, match="pay"):
        Envelope[LevelLadderData].model_validate(body)
