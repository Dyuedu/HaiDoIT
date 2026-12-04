"""FR-34, FR-33, AD-17, NFR-8 — #180: hình response của `GET /api/v1/city-detail` và số giả cho màn thành phố.

Bản giả đọc `city_detail` trong `fake_market.json`; mọi con số do `haido_api.city_detail.build_city_detail` dựng từ số đếm
thô, cùng hàm với bản thật (#181, `test_fr34_city_detail_stat.py`).
"""

import math
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from haido_api.city_detail import CityCell, build_city_detail
from haido_api.fake_market import FakeMarket
from haido_api.main import app
from haido_api.market_source import UnknownCell
from haido_api.schemas.market import CityDetailData
from haido_core.domain.envelope import Envelope

PATH = "/api/v1/city-detail"
client = TestClient(app)


def _get(**params: str) -> dict[str, Any]:
    resp = client.get(PATH, params=params)
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_fr34_hinh_response_va_mac_dinh_la_entry() -> None:
    body = _get(city="ha_noi")
    assert set(body) == {"data", "meta"}
    data = body["data"]
    assert set(data) == {"city", "level", "years", "role", "total_cell_id", "roles", "entry_share", "work_model"}
    assert (data["city"], data["level"], data["years"], data["role"]) == ("ha_noi", "entry", "any", None)
    assert data["total_cell_id"] == "ha_noi.all.entry"
    Envelope[CityDetailData].model_validate(body)


def test_fr34_thu_tu_vai_tro_n_giam_dan_roi_ma_va_vai_tro_khong_tin_bi_bo() -> None:
    data = _get(city="ha_noi")["data"]
    assert [r["role"] for r in data["roles"]] == ["backend", "frontend", "ai_ml", "qa"]  # 140, 90, 45, 20
    assert all(set(r) == {"role", "cell_id", "share"} for r in data["roles"])
    assert data["roles"][0]["cell_id"] == "ha_noi.backend.entry"
    assert "devops" not in {r["role"] for r in data["roles"]}  # 0 tin: không có dòng


def test_fr33_vai_tro_duoi_30_van_co_gia_tri_nhung_mo_nhu_ban_do() -> None:
    body = _get(city="ha_noi")
    rows = {r["role"]: r for r in body["data"]["roles"]}
    assert rows["qa"]["share"]["display"] == "low_sample_shown"
    assert math.isclose(rows["qa"]["share"]["value"], 20 / 295)
    assert rows["qa"]["share"]["kind"] == "composition_share"
    assert rows["backend"]["share"]["display"] == "shown"
    assert body["meta"]["cells"]["ha_noi.qa.entry"]["n"] == 20


def test_fr34_ty_le_nguoi_moi_tinh_tren_o_moi_cap_du_bo_loc_la_entry() -> None:
    body = _get(city="ha_noi")
    es = body["data"]["entry_share"]
    assert (es["entry_cell_id"], es["all_cell_id"]) == ("ha_noi.all.entry", "ha_noi.all")
    assert es["share"]["kind"] == "level_share" and es["share"]["cell_id"] == "ha_noi.all"
    assert math.isclose(es["share"]["value"], 295 / 520)
    assert body["meta"]["cells"]["ha_noi.all"]["n"] == 520
    assert math.isclose(_get(city="ha_noi", level="all")["data"]["entry_share"]["share"]["value"], 295 / 520)


def test_fr34_kieu_lam_viec_du_mau_cong_bang_1_va_khong_tin_khong_tinh_la_onsite() -> None:
    body = _get(city="ha_noi")
    wm = body["data"]["work_model"]
    assert wm["status"] == "measured" and wm["cell_id"] == "ha_noi.all.entry"
    got = {k: wm[k]["value"] for k in ("remote", "hybrid", "onsite", "unstated")}
    assert got == pytest.approx({"remote": 40 / 295, "hybrid": 80 / 295, "onsite": 110 / 295, "unstated": 65 / 295})
    assert math.isclose(sum(got.values()), 1.0)
    assert wm["onsite"]["value"] != pytest.approx((110 + 65) / 295)
    assert wm["note"] == "unstated_not_onsite" and wm["mostly_unstated"] is False  # lưu ý cố định, luôn có khi đã đo
    assert body["meta"]["cells"]["ha_noi.all.entry"]["n_by_measure"] == {"work_model_stated": 230}
    assert body["meta"]["cells"]["ha_noi.all.entry"]["insufficient_by_measure"] == {"work_model_stated": False}


def test_fr34_kieu_lam_viec_theo_vai_tro() -> None:
    body = _get(city="ha_noi", role="backend")
    data = body["data"]
    assert data["role"] == "backend" and data["work_model"]["cell_id"] == "ha_noi.backend.entry"
    assert data["work_model"]["remote"]["value"] == pytest.approx(20 / 140)
    assert len(data["roles"]) == 4  # lọc vai trò chỉ đổi phần kiểu làm việc
    assert body["meta"]["cells"]["ha_noi.backend.entry"]["n_by_measure"] == {"work_model_stated": 120}


def test_fr34_kieu_lam_viec_duoi_30_tin_co_ghi_thi_chi_con_khong_ghi_va_ghi_chu() -> None:
    body = _get(city="da_nang")
    wm = body["data"]["work_model"]
    assert wm["status"] == "measured"
    for k in ("remote", "hybrid", "onsite"):
        assert wm[k]["display"] == "null_data" and wm[k]["value"] is None
    assert wm["unstated"]["value"] == pytest.approx(62 / 80) and wm["unstated"]["display"] == "shown"
    assert wm["note"] == "unstated_not_onsite" and wm["mostly_unstated"] is True
    cell = body["meta"]["cells"][wm["cell_id"]]
    assert cell["n_by_measure"]["work_model_stated"] == 18  # X của "chưa đủ dữ liệu (X/30 ...)"
    assert cell["insufficient_by_measure"]["work_model_stated"] is True
    assert body["meta"]["thresholds"]["min_sample"] == 30


def test_fr34_chua_do_kieu_lam_viec_la_not_measured() -> None:
    wm = _get(city="hai_phong")["data"]["work_model"]
    assert wm["status"] == "not_measured"
    assert all(wm[k] is None for k in ("remote", "hybrid", "onsite", "unstated", "note", "mostly_unstated"))


def test_fr34_moc_so_nam_them_duoi_y_vao_ma_o() -> None:
    data = _get(city="ha_noi", years="1")["data"]
    assert data["years"] == "1" and data["total_cell_id"] == "ha_noi.all.entry.y1"
    assert data["entry_share"]["all_cell_id"] == "ha_noi.all.y1"


def test_fr34_meta_nhu_city_shares() -> None:
    meta = _get(city="ha_noi")["meta"]
    assert meta["thresholds"]["theta_version"] and meta["sources"] and meta["coverage_notes"]
    assert "sources_failed" in meta and meta["snapshot_date"]
    assert meta["cells"]["ha_noi.all.entry"]["seniority_mix"] == {"intern": 25, "fresher": 70, "junior": 200}


@pytest.mark.parametrize(
    "params",
    [
        {},
        {"city": "atlantis"},
        {"city": "Ha_Noi"},
        {"city": "ha_noi", "level": "boss"},
        {"city": "ha_noi", "years": "4"},
        {"city": "ha_noi", "role": "wizard"},
        {"city": "ha_noi", "role": ""},
    ],
)
def test_fr34_ma_la_la_422_invalid_query(params: dict[str, str]) -> None:
    resp = client.get(PATH, params=params)
    assert resp.status_code == 422 and resp.json()["error"]["code"] == "invalid_query", resp.text


def test_fr34_thanh_pho_hop_le_khong_co_tin_la_404_unknown_cell_kem_ngay() -> None:
    resp = client.get(PATH, params={"city": "quang_ninh"})
    assert resp.status_code == 404
    err = resp.json()["error"]
    assert err["code"] == "unknown_cell" and err["snapshot_date"] == "2026-11-03"
    resp = client.get(PATH, params={"city": "ha_noi", "role": "devops"})  # vai trò hợp lệ, 0 tin ở thành phố này
    assert resp.status_code == 404 and resp.json()["error"]["code"] == "unknown_cell"


def test_fr34_ban_gia_ne_unknown_cell_khi_thieu_muc() -> None:
    with pytest.raises(UnknownCell):
        FakeMarket().city_detail(city="quang_ninh", level="entry", years="any", role=None)


# ---------------------------------------------------------------- hợp đồng của schema


def _built(**changes: Any) -> tuple[CityDetailData, dict[str, Any]]:
    cells = {
        ("all", "all"): CityCell(100, {"junior": 100}),
        ("entry", "all"): CityCell(60, {"junior": 60}, (5, 10, 20, 25)),
        ("entry", "a"): CityCell(40, {"junior": 40}, (1, 2, 3, 34)),
        ("entry", "b"): CityCell(20, {"junior": 20}, (1, 2, 3, 14)),
    }
    kw: dict[str, Any] = {
        "city": "ha_noi", "level": "entry", "years": "any", "role": None, "roles": ["a", "b", "c"],
        "cells": cells, "min_sample": 30, "snapshot_date": None,
    }
    kw.update(changes)
    return build_city_detail(**kw)


def test_fr34_dung_response_tu_so_dem_tho() -> None:
    data, cells = _built()
    assert [r.role for r in data.roles] == ["a", "b"]
    assert data.work_model.unstated is not None and data.work_model.unstated.value == pytest.approx(25 / 60)
    assert cells["ha_noi.all.entry"].n_by_measure == {"work_model_stated": 35}


def test_fr34_schema_bat_sai_thu_tu_vai_tro() -> None:
    data, cells = _built()
    swapped = data.model_copy(update={"roles": list(reversed(data.roles))})
    from haido_core.domain.envelope import Meta

    meta = Meta.model_validate({
        "snapshot_date": "2026-11-03", "snapshot_status": "published", "sources": ["itviec"], "sources_failed": [],
        "thresholds": {"min_sample": 30, "theta_core": 0.3, "theta_common": 0.1, "theta_version": "theta-1"},
        "coverage_notes": [{"code": "x", "text": "y"}],
        "cells": {k: v.model_dump() for k, v in cells.items()},
    })
    Envelope[CityDetailData](data=data, meta=meta)
    with pytest.raises(ValidationError, match="thứ tự"):
        Envelope[CityDetailData](data=swapped, meta=meta)


def test_fr34_schema_bat_kieu_lam_viec_khong_cong_bang_1() -> None:
    data, _cells = _built()
    wm = data.work_model
    assert wm.remote is not None
    bad = wm.model_copy(update={"remote": wm.remote.model_copy(update={"value": 0.9})})
    with pytest.raises(ValidationError):
        CityDetailData.model_validate(data.model_copy(update={"work_model": bad}).model_dump())


def test_fr34_khong_co_tin_nao_thi_unknown_cell() -> None:
    with pytest.raises(UnknownCell):
        _built(cells={("all", "all"): CityCell(10, {})})


# ---------------------------------------------------------------- lưu ý cố định, nửa số tin, ngưỡng, ô thiếu (đợt review 2026-12-03)


def _work_cells(n: int, work: tuple[int | None, ...] | None, *, total: int = 100, with_entry: bool = True) -> dict[Any, CityCell]:
    cells = {("all", "all"): CityCell(total, {"junior": total}), ("entry", "all"): CityCell(n, {"junior": n}, work)}  # type: ignore[arg-type]
    cells[("entry", "a")] = CityCell(n, {"junior": n}, work)  # type: ignore[arg-type]
    if not with_entry:
        del cells[("entry", "all")], cells[("entry", "a")]
        cells[("all", "a")] = CityCell(total, {"junior": total})
    return cells


def _wm(unstated: int, n: int = 100) -> Any:
    return _built(roles=["a"], cells=_work_cells(n, (n - unstated, 0, 0, unstated)))[0].work_model


@pytest.mark.parametrize(("unstated", "n", "mostly"), [(0, 100, False), (50, 100, False), (51, 100, True), (50, 99, True), (49, 99, False)])
def test_fr34_ghi_chu_co_dinh_luon_co_va_mostly_unstated_theo_nua_so_tin(unstated: int, n: int, mostly: bool) -> None:
    wm = _wm(unstated, n)
    assert wm.note == "unstated_not_onsite"  # luôn có khi đã đo, không tùy tỷ lệ
    assert wm.mostly_unstated is mostly  # unstated * 2 > n; đúng một nửa là false


@pytest.mark.parametrize(("unstated", "shown"), [(70, True), (71, False)])
def test_fr34_ngung_30_tin_co_ghi_kieu_lam_viec_29_an_30_hien(unstated: int, shown: bool) -> None:
    wm = _wm(unstated)  # có ghi = 100 - unstated: 30 hoặc 29
    assert wm.remote is not None and wm.remote.display.value == ("shown" if shown else "null_data")
    assert wm.unstated is not None and wm.unstated.value == pytest.approx(unstated / 100)


def test_fr34_chua_do_thi_khong_co_ghi_chu_va_mostly_unstated() -> None:
    wm = _built(roles=["a"], cells=_work_cells(60, None))[0].work_model
    assert wm.status == "not_measured" and wm.note is None and wm.mostly_unstated is None


def test_fr34_ty_le_nguoi_moi_la_null_data_khi_thieu_o_moi_cap_hoac_o_entry_khong_nem_loi() -> None:
    no_all = {k: v for k, v in _work_cells(60, (60, 0, 0, 0)).items() if k != ("all", "all")}
    data, metas = _built(roles=["a"], level="mid", cells={("mid", "all"): CityCell(50, {"mid": 50}), ("mid", "a"): CityCell(50, {"mid": 50})} | no_all)
    es = data.entry_share
    assert es.share.display.value == "null_data" and es.share.value is None
    assert es.entry_cell_id in metas and es.all_cell_id in metas  # response vẫn qua Envelope
    data, _ = _built(roles=["a"], level="all", cells={("all", "all"): CityCell(100, {"junior": 100}), ("all", "a"): CityCell(100, {"junior": 100})})
    assert data.entry_share.share.display.value == "null_data" and data.entry_share.share.value is None


def test_fr34_o_entry_nhieu_hon_o_moi_cap_la_du_lieu_hong() -> None:
    with pytest.raises(RuntimeError, match="nhiều hơn"):
        _built(roles=["a"], cells=_work_cells(120, (120, 0, 0, 0), total=100))


def test_fr34_kieu_lam_viec_null_mot_phan_o_o_dang_doc_la_du_lieu_hong_con_o_khac_thi_khong() -> None:
    cells = _work_cells(60, (60, 0, 0, 0))
    cells[("entry", "b")] = CityCell(20, {"junior": 20}, (5, None, 5, 10))  # type: ignore[arg-type]
    _built(roles=["a", "b"], cells=cells)  # ô `b` không phải ô đang đọc: không hỏng
    with pytest.raises(RuntimeError, match="NULL một phần"):
        _built(roles=["a", "b"], role="b", cells=cells)


def test_fr34_schema_bat_thieu_work_model_stated_trong_meta_khi_da_do() -> None:
    from haido_core.domain.envelope import Meta

    data, cells = _built()
    cells = {k: v.model_copy(update={"n_by_measure": {}, "insufficient_by_measure": {}}) for k, v in cells.items()}
    meta = Meta.model_validate({
        "snapshot_date": "2026-11-03", "snapshot_status": "published", "sources": ["itviec"], "sources_failed": [],
        "thresholds": {"min_sample": 30, "theta_core": 0.3, "theta_common": 0.1, "theta_version": "theta-1"},
        "coverage_notes": [{"code": "x", "text": "y"}],
        "cells": {k: v.model_dump() for k, v in cells.items()},
    })
    with pytest.raises(ValidationError, match="work_model_stated"):
        Envelope[CityDetailData](data=data, meta=meta)


def test_fr34_schema_bat_note_hoac_mostly_unstated_sai() -> None:
    data, _cells = _built()
    wm = data.work_model
    for bad in ({"note": None}, {"mostly_unstated": True}, {"mostly_unstated": None}):
        with pytest.raises(ValidationError):
            CityDetailData.model_validate(data.model_copy(update={"work_model": wm.model_copy(update=bad)}).model_dump())


@pytest.mark.parametrize("city", ["ho_chi_minh", "remote", "abroad", "unknown"])
def test_fr34_ban_do_bam_duoc_moi_o_nen_ban_gia_co_chi_tiet(city: str) -> None:
    """Bản đồ cho bấm mọi mã thành phố kể cả `remote`, `abroad`, `unknown`: bản giả phải trả 200 ở cấp mặc định."""
    body = _get(city=city)
    assert body["data"]["city"] == city and body["data"]["roles"]
