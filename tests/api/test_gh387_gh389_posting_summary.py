"""AD-22, DEC-6 — tóm tắt đầu kết quả Soi tin (#389) và kỹ năng còn thiếu thành việc tiếp theo (#387).

Máy chủ quyết thứ tự kỹ năng còn thiếu (`data.next_steps`) và mọi phán đoán của tóm tắt (`data.summary`): đếm cốt lõi có/tổng,
mức đòi hỏi so với tin tương tự, vị trí lương, số dấu hiệu cần tự kiểm. Web chỉ in (test web: `web/tests/gh387-gh388-gh389-*`).
Hai phần được gắn ở route sau khi nguồn trả, bằng hàm thuần `haido_api.posting_summary`, nên nguồn giả và nguồn `stat` cùng có.
"""

import copy
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from posting_samples import HAVE_16_OF_18, POSTING_SKILLS, csv
from pydantic import ValidationError

from haido_api.main import app
from haido_api.posting_summary import (
    SummaryThresholds,
    attach,
    build_summary,
    demand_of,
    load_summary_thresholds,
    next_steps_of,
)
from haido_api.schemas.posting import GROUP_ORDER, PostingCheckData, PostingMarket
from haido_core.config import ConfigError
from haido_core.domain.envelope import Envelope

URL = "/api/v1/posting-check"
SKILLS = csv(POSTING_SKILLS)
FULL = {
    "role": "backend",
    "level": "junior",
    "skills": SKILLS,
    "years_min": "1",
    "salary_min": "10000000",
    "salary_max": "18000000",
    "salary_currency": "vnd",
    "salary_period": "month",
    "company_named": "true",
    "duties_described": "true",
    "title_level": "junior",
    "contacts": "zalo",
    "fees": "0",
}


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(app)


def _get(client: TestClient, **params: str) -> dict[str, Any]:
    resp = client.get(URL, params=params)
    assert resp.status_code == 200, resp.text
    body: dict[str, Any] = resp.json()
    Envelope[PostingCheckData].model_validate(body)
    return body


def _pct(value: float | None, cell: str = "vn.backend") -> dict[str, Any]:
    return {"value": value, "kind": "percentile", "display": "shown" if value is not None else "null_data", "cell_id": cell}


def _market(years: float | None | str, skill_count: float | None) -> PostingMarket:
    """Mục `market` `ready` dựng tay: số là phân vị đã tính của máy chủ; `"not_stated"` là tin không ghi số năm."""

    def part(value: float | None | str) -> dict[str, Any]:
        if value == "not_stated":
            return {"state": "not_stated", "percentile": None, "ci_low": None, "ci_high": None}
        if value is None:
            return {"state": "not_enough_data", "percentile": _pct(None), "ci_low": None, "ci_high": None}
        return {"state": "compared", "percentile": _pct(float(value)), "ci_low": None, "ci_high": None}  # type: ignore[arg-type]

    return PostingMarket.model_validate(
        {
            "status": "ready",
            "cell_id": "vn.backend",
            "note": "comparisons_not_verdict",
            "years": part(years),
            "skill_count": part(skill_count),
            "salary": {"state": "not_stated", "position": None, "low": None, "median": None, "compared_vnd_month": None, "high": None, "converted": None, "note": "salary_not_stated"},
        }
    )


# ------------------------------------------------------------------------------------------------ #387 việc tiếp theo


def test_ad22_gh387_ac1_ky_nang_thieu_theo_nhom_roi_ty_le_giam_dan(client: TestClient) -> None:
    data = _get(client, role="backend", level="junior", skills=SKILLS, have="java,sql")["data"]
    skills = data["match"]["skills"]
    missing = [s for s in skills if s["have"] is False]
    rank = {g: i for i, g in enumerate(GROUP_ORDER)}
    expected = sorted(missing, key=lambda s: (rank[s["group"]], -s["rate"]["value"], s["skill"]["code"]))
    assert data["next_steps"] == [s["skill"]["code"] for s in expected]
    assert data["next_steps"] == ["spring_boot", "git", "docker", "mysql", "kafka", "linux"]


def test_ad22_gh387_ac1_chi_ky_nang_ho_so_thieu(client: TestClient) -> None:
    data = _get(client, role="backend", level="junior", skills=SKILLS, have=csv(HAVE_16_OF_18))["data"]
    assert data["next_steps"] == ["kafka", "linux"]
    assert not set(data["next_steps"]) & set(data["match"]["cv_first"])


def test_ad22_gh387_ac3_khong_ho_so_thi_next_steps_rong(client: TestClient) -> None:
    data = _get(client, role="backend", level="junior", skills=SKILLS)["data"]
    assert data["has_profile"] is False
    assert data["next_steps"] == []


def test_ad22_gh387_ac4_schema_tu_choi_thu_tu_sai_hay_ky_nang_da_co(client: TestClient) -> None:
    body = _get(client, role="backend", level="junior", skills=SKILLS, have="java,sql")
    wrong_order = copy.deepcopy(body)
    wrong_order["data"]["next_steps"] = list(reversed(body["data"]["next_steps"]))
    with pytest.raises(ValidationError, match="next_steps"):
        Envelope[PostingCheckData].model_validate(wrong_order)
    has_it = copy.deepcopy(body)
    has_it["data"]["next_steps"] = ["java", *body["data"]["next_steps"]]
    with pytest.raises(ValidationError, match="next_steps"):
        Envelope[PostingCheckData].model_validate(has_it)


def test_ad22_gh387_next_steps_of_la_ham_thuan_theo_match(client: TestClient) -> None:
    body = _get(client, role="backend", level="junior", skills=SKILLS, have="java,sql")
    data = PostingCheckData.model_validate(body["data"])
    assert next_steps_of(data) == body["data"]["next_steps"]


# ------------------------------------------------------------------------------------------------ #389 tóm tắt


def test_ad22_gh389_ac1_co_ho_so_dem_cot_loi_co_tren_tong(client: TestClient) -> None:
    data = _get(client, **FULL, have="java,sql")["data"]
    summary = data["summary"]
    core = next(g for g in data["match"]["groups"] if g["group"] == "core")
    assert summary["skills"] == "compared"
    assert (summary["core_had"], summary["core_total"]) == (core["had"], core["total"]) == (2, 4)


def test_ad22_gh389_ac1_khong_ho_so_khong_dem_cot_loi(client: TestClient) -> None:
    summary = _get(client, **FULL)["data"]["summary"]
    assert summary["skills"] == "no_profile"
    assert summary["core_had"] is None and summary["core_total"] is None


def test_ad22_gh389_ac1_so_dau_hieu_can_kiem_la_so_dau_hieu_kich_hoat(client: TestClient) -> None:
    data = _get(client, **FULL, have="java,sql")["data"]
    triggered = [s["code"] for s in data["warnings"]["signs"] if s["status"] == "triggered"]
    assert data["summary"]["signs_triggered"] == len(triggered) == 1


def test_ad22_gh389_ac2_vi_tri_luong_la_co_cua_may_chu(client: TestClient) -> None:
    data = _get(client, role="backend", level="intern", skills=SKILLS, years_min="2", salary_min="1000", salary_max="1500",
                salary_currency="usd", salary_period="month")["data"]
    salary = data["market"]["salary"]
    assert salary["state"] == "compared"
    assert data["summary"]["pay"] == salary["position"]


@pytest.mark.parametrize(
    ("years", "skill_count", "expected"),
    [
        (80.0, 40.0, "higher"),  # một thước từ ngưỡng cao trở lên
        (40.0, 75.0, "higher"),  # đúng ngưỡng cao
        (20.0, 10.0, "lower"),  # mọi thước đã so đều từ ngưỡng thấp trở xuống
        (25.0, 25.0, "lower"),
        (50.0, 20.0, "similar"),
        ("not_stated", 74.0, "similar"),  # chỉ so số kỹ năng khi tin không ghi số năm
        ("not_stated", 90.0, "higher"),
        (None, None, "not_enough_data"),
        ("not_stated", None, "not_enough_data"),
    ],
)
def test_ad22_gh389_ac2_muc_doi_hoi_theo_nguong_cua_config(years: Any, skill_count: Any, expected: str) -> None:
    assert demand_of(_market(years, skill_count), SummaryThresholds(high=75, low=25)) == expected


def test_ad22_gh389_ac2_market_not_ready_thi_ca_hai_phan_doan_not_ready(client: TestClient) -> None:
    body = _get(client, **FULL, have="java,sql")
    data = PostingCheckData.model_validate(body["data"])
    not_ready = data.model_copy(
        update={
            "market": PostingMarket(status="not_ready", cell_id=None, years=None, skill_count=None, salary=None, note=None),
            "summary": None,
        }
    )
    summary = build_summary(not_ready, load_summary_thresholds())
    assert (summary.demand, summary.pay) == ("not_ready", "not_ready")


def test_ad22_gh389_ac3_thieu_du_lieu_thi_noi_ro(client: TestClient) -> None:
    # junior-full: số năm 24/30 chưa đủ, lương 9/30 chưa đủ, số kỹ năng có phân vị 72.
    data = _get(client, **FULL, have="java,sql")["data"]
    assert data["market"]["salary"]["state"] == "not_enough_data"
    assert data["summary"]["pay"] == "not_enough_data"
    assert data["summary"]["demand"] == "similar"
    entry = _get(client, role="data_engineer", level="entry", skills="python,sql,airflow", have="python")["data"]
    assert entry["match"]["status"] == "not_enough_data"
    assert entry["summary"]["skills"] == "not_enough_data"
    assert entry["summary"]["core_had"] is None


def test_ad22_gh389_ac3_warnings_not_ready_thi_khong_dem(client: TestClient) -> None:
    summary = _get(client, role="backend", level="junior", skills=SKILLS)["data"]["summary"]
    assert summary["signs_triggered"] is None
    assert summary["signs"] == "not_ready"


def test_ad22_gh389_schema_tu_choi_tom_tat_lech_voi_cac_muc(client: TestClient) -> None:
    body = _get(client, **FULL, have="java,sql")
    for field, value in (("core_had", 3), ("pay", "above"), ("signs_triggered", 4), ("demand", "not_ready")):
        broken = copy.deepcopy(body)
        broken["data"]["summary"][field] = value
        with pytest.raises(ValidationError, match="summary"):
            Envelope[PostingCheckData].model_validate(broken)


def test_ad10_gh389_nguong_doc_tu_rules_toml(tmp_path: Path) -> None:
    thresholds = load_summary_thresholds()
    assert (thresholds.high, thresholds.low) == (75, 25)
    bad = tmp_path / "rules.toml"
    bad.write_text("[posting_summary]\ndemand_high_percentile = 20\ndemand_low_percentile = 30\n", encoding="utf-8")
    with pytest.raises(ConfigError):
        load_summary_thresholds(bad)
    bad.write_text("config_version = 'x'\n", encoding="utf-8")
    with pytest.raises(ConfigError):
        load_summary_thresholds(bad)


def test_ad22_gh389_attach_tinh_lai_tu_chinh_envelope_va_tat_dinh(client: TestClient) -> None:
    body = _get(client, **FULL, have="java,sql")
    envelope = Envelope[PostingCheckData].model_validate(body)
    bare = envelope.model_copy(update={"data": envelope.data.model_copy(update={"summary": None, "next_steps": None})})
    once = attach(bare).model_dump(mode="json")
    twice = attach(bare).model_dump(mode="json")
    assert once == twice == body


def test_ad22_gh389_route_luon_gan_tom_tat_va_next_steps(client: TestClient) -> None:
    for params in ({"role": "backend", "level": "junior", "skills": SKILLS}, {"role": "backend", "level": "unknown", "skills": "java"}):
        data = _get(client, **params)["data"]
        assert data["summary"] is not None
        assert data["next_steps"] is not None
