"""AD-17, AD-22 — `GET /api/v1/level-ladder` bản giả (#188-#190, US-A9 #118).

AC1 số tin mỗi cấp; AC2 bước đủ mẫu có kỹ năng tăng với hai tỷ lệ; AC3 bước thiếu mẫu có X/30; AC5 không dự đoán thời gian hay khả năng.
AC4 (lương theo cấp) làm ở #191 theo DEC-10 #136: `levels[].pay`; xem `test_gh191_level_pay.py`.
"""

import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from haido_api.fake_market import FakeMarket
from haido_api.main import create_app
from haido_api.routes.market import SOURCE_ENV
from haido_core.config import load_rules

PATH = "/api/v1/level-ladder"
RULES = load_rules()
RAW = json.loads((Path(__file__).resolve().parents[2] / "haido_api" / "fixtures" / "fake_market.json").read_text(encoding="utf-8"))
LEVELS = ["intern", "fresher", "junior", "mid", "senior", "lead"]


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(create_app({op: FakeMarket() for op in SOURCE_ENV}))


def _get(client: TestClient, **params: str) -> dict:
    resp = client.get(PATH, params=params)
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_ad17_gh118_ac1_sau_cap_theo_thu_tu_so_tin_la_seniority_mix_cua_o_vai_tro(client: TestClient) -> None:
    body = _get(client, role="backend")
    data = body["data"]
    mix = RAW["cells"]["vn.backend"]["seniority_mix"]
    assert [lv["level"] for lv in data["levels"]] == LEVELS
    assert {lv["level"]: lv["count"] for lv in data["levels"]} == {level: mix.get(level, 0) for level in LEVELS}
    assert data["n_total"] == RAW["cells"]["vn.backend"]["n"] == body["meta"]["cells"][data["cell_id"]]["n"]
    assert data["levels"][-1]["count"] == 0  # Lead không có tin: hiện 0, không thiếu dòng


def test_ad17_gh118_ac1_cap_duoi_30_van_co_so_dem(client: TestClient) -> None:
    levels = {lv["level"]: lv for lv in _get(client, role="backend")["data"]["levels"]}
    assert levels["intern"]["count"] == 13 < RULES.min_sample and levels["fresher"]["count"] == 7


def test_ad17_gh118_meta_moi_cap_co_o_voi_n_va_skill_count(client: TestClient) -> None:
    body = _get(client, role="backend")
    for lv in body["data"]["levels"]:
        cell = body["meta"]["cells"][lv["cell_id"]]
        assert cell["n"] == lv["count"] and cell["n_by_measure"]["skill_count"] == lv["n_scanned"]
        assert set(cell["n_by_measure"]) == {"skill_count", "salary"}  # #191
        assert cell["insufficient_by_measure"]["skill_count"] is (lv["n_scanned"] < RULES.min_sample)
    assert body["data"]["cell_id"] in body["meta"]["cells"]


def test_ad17_gh118_ac2_buoc_du_mau_co_ky_nang_tang_voi_hai_ty_le_va_toi_da_5(client: TestClient) -> None:
    body = _get(client, role="backend")
    steps = {(s["lower"], s["upper"]): s for s in body["data"]["steps"]}
    ok = [s for s in steps.values() if s["status"] == "ok"]
    assert len(ok) >= 2
    levels = {lv["level"]: lv for lv in body["data"]["levels"]}
    for step in ok:
        assert levels[step["lower"]]["n_scanned"] >= RULES.min_sample <= levels[step["upper"]]["n_scanned"]
        assert 0 < len(step["skills"]) <= 5
        for item in step["skills"]:
            assert item["lower"]["kind"] == item["upper"]["kind"] == "skill_rate"
            assert item["lower"]["cell_id"] == levels[step["lower"]]["cell_id"] and item["upper"]["cell_id"] == levels[step["upper"]]["cell_id"]
            assert item["upper"]["value"] > item["lower"]["value"]
            assert item["skill"]["name"]
    stored = RAW["level_ladder"]["backend"]
    rising = [c for c in stored["mid"]["n_with"] if stored["mid"]["n_with"][c] / 60 > stored["junior"]["n_with"].get(c, 0) / 32]
    assert len(rising) > 5  # bản giả để giới hạn 5 có tác dụng
    assert len(steps[("junior", "mid")]["skills"]) == 5


def test_ad5_gh118_thu_tu_moi_buoc_theo_muc_tang_roi_ty_le_cap_tren_roi_ma(client: TestClient) -> None:
    for step in _get(client, role="backend")["data"]["steps"]:
        keys = [(-round(s["upper"]["value"] - s["lower"]["value"], 12), -s["upper"]["value"], s["skill"]["code"]) for s in step["skills"]]
        assert keys == sorted(keys)


def test_ad22_gh118_ty_le_bang_n_with_chia_n_scanned_cua_fixture(client: TestClient) -> None:
    body = _get(client, role="backend")
    stored = RAW["level_ladder"]["backend"]
    step = next(s for s in body["data"]["steps"] if s["lower"] == "junior")
    for item in step["skills"]:
        code = item["skill"]["code"]
        assert item["lower"]["value"] == stored["junior"]["n_with"].get(code, 0) / stored["junior"]["n_scanned"]
        assert item["upper"]["value"] == stored["mid"]["n_with"][code] / stored["mid"]["n_scanned"]


def test_ad17_gh118_ac3_buoc_thieu_mau_not_enough_data_skills_rong_va_co_x_tren_30(client: TestClient) -> None:
    body = _get(client, role="backend")
    levels = {lv["level"]: lv for lv in body["data"]["levels"]}
    steps = {s["lower"]: s for s in body["data"]["steps"]}
    for lower in ("intern", "fresher", "senior"):
        assert steps[lower]["status"] == "not_enough_data" and steps[lower]["skills"] == []
    assert levels["intern"]["n_scanned"] == 13 and levels["fresher"]["n_scanned"] == 7 and levels["lead"]["n_scanned"] == 0
    assert body["meta"]["thresholds"]["min_sample"] == 30


def test_ad17_gh118_vai_tro_khong_buoc_nao_du_mau_van_200_va_5_buoc_not_enough_data(client: TestClient) -> None:
    data = _get(client, role="data_engineer")["data"]
    assert [s["status"] for s in data["steps"]] == ["not_enough_data"] * 5
    assert {lv["level"]: lv["count"] for lv in data["levels"]} == {"intern": 0, "fresher": 0, "junior": 4, "mid": 0, "senior": 18, "lead": 0}


def test_ad17_gh118_vai_tro_khong_co_muc_ladder_van_tra_so_tin_va_moi_buoc_not_enough_data(client: TestClient) -> None:
    data = _get(client, role="ai_ml")["data"]
    assert data["n_total"] == RAW["cells"]["vn.ai_ml"]["n"] and data["levels"][1]["count"] == 123
    assert all(lv["n_scanned"] == 0 for lv in data["levels"]) and all(s["status"] == "not_enough_data" for s in data["steps"])


def test_ad17_gh118_role_all_422_vai_tro_la_422_thieu_role_422(client: TestClient) -> None:
    assert client.get(PATH, params={"role": "all"}).status_code == 422
    assert client.get(PATH, params={"role": "khong_co_vai_tro"}).status_code == 422
    assert client.get(PATH).status_code == 422


def test_ad17_gh118_moi_vai_tro_cua_config_tra_200(client: TestClient) -> None:
    for role in RULES.roles:
        data = _get(client, role=role)["data"]
        assert data["role"] == role and len(data["levels"]) == 6 and len(data["steps"]) == 5


def test_ad17_gh118_ac5_khong_co_truong_du_doan_thoi_gian_hay_xac_suat(client: TestClient) -> None:
    text = json.dumps(_get(client, role="backend")["data"], ensure_ascii=False).lower()
    for word in ("duration", "months", "years", "probability", "chance", "eta"):
        assert f'"{word}' not in text, word


def test_ad17_gh118_nguon_dung_bien_skill_rates() -> None:
    assert SOURCE_ENV["skill_rates"] == "HAIDO_MARKET_SOURCE_SKILL_RATES"


FORBIDDEN_VI = (
    "năm", "tháng", "mất bao lâu", "thời gian", "khả năng", "cơ hội", "xác suất", "dự kiến", "sẽ lên", "thăng tiến nhanh",
    "phần lớn", "đa số", "phổ biến", "hay gặp", "thường gặp", "nhiều tin", "mọi tin", "hầu hết", "thường chạy",
)  # AC5 của hợp đồng A9 + cụm tần suất FR-23; không có "dự đoán" vì câu "không phải dự đoán" phủ định


def _strings(node: object, *, skip_skill_names: bool = False, key: str = ""):
    """Mọi giá trị chuỗi của một cây JSON; tên kỹ năng (`skill.name`, từ bộ từ vựng, vd. "Quản lý thời gian") bỏ khi `skip_skill_names`."""
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for k, v in node.items():
            if skip_skill_names and key == "skill" and k == "name":
                continue
            yield from _strings(v, skip_skill_names=skip_skill_names, key=k)
    elif isinstance(node, list):
        for v in node:
            yield from _strings(v, skip_skill_names=skip_skill_names, key=key)


@pytest.mark.parametrize("role", ["backend", "data_engineer"])
def test_ad17_gh118_ac5_hinh_response_la_dung_cac_khoa_va_chu_khong_co_tu_cam(client: TestClient, role: str) -> None:
    body = _get(client, role=role)
    data = body["data"]
    assert set(data) == {"role", "cell_id", "n_total", "levels", "steps"}
    assert all(set(lv) == {"level", "count", "cell_id", "n_scanned", "pay"} for lv in data["levels"])
    assert all(set(step) == {"lower", "upper", "status", "skills"} for step in data["steps"])
    items = [item for step in data["steps"] for item in step["skills"]]
    assert (role == "data_engineer") == (not items)
    assert all(set(item) == {"skill", "lower", "upper"} for item in items)
    assert all(set(item["skill"]) == {"code", "name"} for item in items)
    assert all(set(item[side]) == {"value", "kind", "display", "cell_id"} for item in items for side in ("lower", "upper"))
    texts = [*_strings(data, skip_skill_names=True), *_strings([n["text"] for n in body["meta"]["coverage_notes"]])]
    assert len(texts) > 30
    for text in texts:
        for word in FORBIDDEN_VI:
            assert word not in text.lower(), (word, text)


def test_ad17_gh118_ac5_ten_ky_nang_co_chu_cam_la_ten_khong_phai_loi_du_doan() -> None:
    from haido_core.vocab.skills import find_seed_skill

    seed = find_seed_skill("time_management")
    assert seed is not None and "thời gian" in seed.name_vi.lower()  # tên kỹ năng của từ vựng: không thuộc AC5, nên bị bỏ khi quét
    node = {"steps": [{"skills": [{"skill": {"code": "time_management", "name": seed.name_vi}}]}]}
    assert seed.name_vi not in list(_strings(node, skip_skill_names=True))
    assert seed.name_vi in list(_strings(node))


def test_ad17_gh118_ladder_levels_cua_web_bang_config() -> None:
    """`web/lib/level-ladder.ts` chép tay sáu cấp; đổi `[labels.level]` mà quên sửa web thì test này đỏ."""
    from haido_api.level_ladder import ladder_levels

    source = (Path(__file__).resolve().parents[2] / "web" / "lib" / "level-ladder.ts").read_text(encoding="utf-8")
    match = re.search(r"export const LADDER_LEVELS: readonly string\[\] = \[([^\]]*)\]", source)
    assert match is not None
    assert re.findall(r'"([^"]+)"', match.group(1)) == ladder_levels(RULES)
