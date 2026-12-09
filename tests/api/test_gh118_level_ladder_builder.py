"""AD-5, AD-17, AD-22 — `build_level_ladder` (#188-#190, US-A9 #118): số đếm theo cấp, trạng thái bước, thứ tự và giới hạn kỹ năng tăng."""

import logging
from itertools import pairwise

import pytest

from haido_api.level_ladder import build_level_ladder, ladder_levels
from haido_api.schemas.market import RISE_LIMIT
from haido_core.config import load_rules

RULES = load_rules()
LEVELS = ladder_levels(RULES)
MIN = RULES.min_sample


def _build(mix: dict[str, int], scanned: dict[str, int], rates: dict[str, dict[str, float]], total: int | None = None):
    return build_level_ladder(
        role="backend", levels=LEVELS, n_total=sum(mix.values()) if total is None else total, seniority_mix=mix,
        scanned=scanned, rates=rates, min_sample=MIN,
    )


def _step(data, lower: str):
    return next(s for s in data.steps if s.lower == lower)


def test_ad17_gh118_thang_la_sau_cap_theo_config_khong_co_unknown() -> None:
    assert LEVELS == ["intern", "fresher", "junior", "mid", "senior", "lead"]
    data, _ = _build({}, {}, {})
    assert [lv.level for lv in data.levels] == LEVELS
    assert [(s.lower, s.upper) for s in data.steps] == list(pairwise(LEVELS))


def test_ad17_gh118_ac1_so_tin_moi_cap_tu_seniority_mix_cap_thieu_la_0() -> None:
    data, cells = _build({"intern": 8, "junior": 40, "senior": 31, "unknown": 5}, {}, {})
    assert {lv.level: lv.count for lv in data.levels} == {"intern": 8, "fresher": 0, "junior": 40, "mid": 0, "senior": 31, "lead": 0}
    assert data.n_total == 84 and data.cell_id == "vn.backend"
    assert cells["vn.backend"].n == 84
    assert cells["vn.backend.fresher"].n == 0 and cells["vn.backend.junior"].n == 40


def test_ad17_gh118_so_dem_duoi_30_van_hien_khong_bi_an() -> None:
    data, _ = _build({"intern": 3}, {}, {})
    assert next(lv for lv in data.levels if lv.level == "intern").count == 3


def test_ad17_gh118_meta_o_cap_co_skill_count_bang_n_scanned_va_insufficient() -> None:
    _, cells = _build({"junior": 40, "mid": 50}, {"junior": 29, "mid": 30}, {})
    assert cells["vn.backend.junior"].n_by_measure == {"skill_count": 29, "salary": 0}  # #191: thêm thước lương, không có phân bố là 0
    assert cells["vn.backend.junior"].insufficient_by_measure == {"skill_count": True, "salary": True}
    assert cells["vn.backend.mid"].insufficient_by_measure == {"skill_count": False, "salary": True}
    assert cells["vn.backend.lead"].n_by_measure == {"skill_count": 0, "salary": 0}


@pytest.mark.parametrize(("low", "high", "status"), [(30, 30, "ok"), (29, 30, "not_enough_data"), (30, 29, "not_enough_data"), (0, 99, "not_enough_data")])
def test_ad17_gh118_ac2_ac3_buoc_ok_khi_ca_hai_cap_tu_30(low: int, high: int, status: str) -> None:
    data, _ = _build({"junior": 100, "mid": 100}, {"junior": low, "mid": high}, {"junior": {"java": 0.1}, "mid": {"java": 0.5}})
    step = _step(data, "junior")
    assert step.status == status
    assert bool(step.skills) == (status == "ok")


def test_ad5_gh118_chi_ky_nang_tang_bang_hoac_giam_bi_loai() -> None:
    rates = {"junior": {"java": 0.5, "sql": 0.4, "git": 0.2}, "mid": {"java": 0.5, "sql": 0.3, "git": 0.25, "docker": 0.1}}
    data, _ = _build({"junior": 40, "mid": 40}, {"junior": 40, "mid": 40}, rates)
    assert [s.skill.code for s in _step(data, "junior").skills] == ["git", "docker"] or [s.skill.code for s in _step(data, "junior").skills] == ["docker", "git"]
    assert {s.skill.code for s in _step(data, "junior").skills} == {"git", "docker"}  # java bằng nhau, sql giảm: không vào


def test_ad5_gh118_thu_tu_muc_tang_giam_dan_roi_ty_le_cap_tren_roi_ma() -> None:
    rates = {
        "junior": {"git": 0.0, "java": 0.5, "sql": 0.25, "docker": 0.0, "redis": 0.0},
        "mid": {"git": 0.5, "java": 0.75, "sql": 0.5, "docker": 0.25, "redis": 0.25},
    }
    data, _ = _build({"junior": 40, "mid": 40}, {"junior": 40, "mid": 40}, rates)
    # tăng: git +0.5; java, sql +0.25 (hòa) -> tỷ lệ cấp trên java 0.75 trước sql 0.5; docker, redis +0.25 hòa, 0.25: theo mã docker trước redis
    assert [s.skill.code for s in _step(data, "junior").skills] == ["git", "java", "sql", "docker", "redis"]


def test_ad5_gh118_hoa_het_thi_theo_ma_tang_dan() -> None:
    rates = {"junior": {}, "mid": {"redis": 0.25, "docker": 0.25, "kafka": 0.25}}
    data, _ = _build({"junior": 40, "mid": 40}, {"junior": 40, "mid": 40}, rates)
    assert [s.skill.code for s in _step(data, "junior").skills] == ["docker", "kafka", "redis"]


def test_ad5_gh118_toi_da_5_ky_nang_giu_5_dau_cua_thu_tu() -> None:
    codes = ["java", "sql", "git", "docker", "redis", "kafka", "linux", "mysql"]
    rates = {"junior": {}, "mid": {c: 0.1 * (i + 1) for i, c in enumerate(codes)}}
    data, _ = _build({"junior": 40, "mid": 40}, {"junior": 40, "mid": 40}, rates)
    assert RISE_LIMIT == 5
    assert [s.skill.code for s in _step(data, "junior").skills] == ["mysql", "linux", "kafka", "redis", "docker"]


def test_ad22_gh118_hai_ty_le_la_stat_skill_rate_cua_o_hai_cap_khong_co_hieu() -> None:
    data, _ = _build({"junior": 40, "mid": 50}, {"junior": 40, "mid": 50}, {"junior": {"java": 0.25}, "mid": {"java": 0.5}})
    item = _step(data, "junior").skills[0]
    assert (item.lower.value, item.lower.kind.value, item.lower.cell_id, item.lower.display.value) == (0.25, "skill_rate", "vn.backend.junior", "shown")
    assert (item.upper.value, item.upper.cell_id) == (0.5, "vn.backend.mid")
    assert set(item.model_dump()) == {"skill", "lower", "upper"}
    assert item.skill.name


def test_ad5_gh118_ok_nhung_khong_ky_nang_nao_tang_la_ok_va_rong() -> None:
    data, _ = _build({"junior": 40, "mid": 40}, {"junior": 40, "mid": 40}, {"junior": {"java": 0.5}, "mid": {"java": 0.5}})
    step = _step(data, "junior")
    assert step.status == "ok" and step.skills == []


def test_ad5_gh118_ky_nang_thieu_o_cap_duoi_la_ty_le_0() -> None:
    data, _ = _build({"junior": 40, "mid": 40}, {"junior": 40, "mid": 40}, {"junior": {}, "mid": {"java": 0.5}})
    assert _step(data, "junior").skills[0].lower.value == 0.0


def test_ad5_gh118_ma_ngoai_tu_vung_bi_bo_truoc_khi_cat_5() -> None:
    rates = {"junior": {}, "mid": {"zz_da_bo": 0.9, "java": 0.1, "sql": 0.2, "git": 0.3, "docker": 0.4, "redis": 0.5, "kafka": 0.6}}
    data, _ = _build({"junior": 40, "mid": 40}, {"junior": 40, "mid": 40}, rates)
    codes = [s.skill.code for s in _step(data, "junior").skills]
    assert "zz_da_bo" not in codes and codes == ["kafka", "redis", "docker", "git", "sql"]


def test_ad17_gh118_n_scanned_lon_hon_so_tin_cua_cap_la_loi_du_lieu() -> None:
    with pytest.raises(ValueError, match="n_scanned"):
        _build({"junior": 10}, {"junior": 11}, {})


def test_ad17_gh118_cap_ngoai_thang_trong_seniority_mix_bi_bo_va_ghi_canh_bao_khong_lam_hong_ca_vai_tro(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.WARNING, logger="haido_api.level_ladder"):
        data, cells = _build({"principal": 3, "junior": 40, "unknown": 2}, {}, {}, total=45)
    assert "principal" in caplog.text and "backend" in caplog.text
    assert [lv.level for lv in data.levels] == LEVELS and {lv.level: lv.count for lv in data.levels}["junior"] == 40
    assert data.n_total == 45 and "principal" not in {lv.level for lv in data.levels}
    assert cells["vn.backend"].seniority_mix == {"junior": 40, "unknown": 2}  # meta không in cấp lạ


def test_ad17_gh118_ty_le_ngoai_0_1_la_loi_du_lieu() -> None:
    with pytest.raises(ValueError, match="0..1"):
        _build({"junior": 40, "mid": 40}, {"junior": 40, "mid": 40}, {"junior": {}, "mid": {"java": 1.5}})
