"""FR-30, AD-22, AD-26, DEC-10 — #125 so tin dán với thị trường (#240, #241, #242, #243).

Mỗi test mang mã FR/AD của luật nó giữ và số AC của #125:

- AC1: ô có từ 30 tin thì số năm và số kỹ năng là phân vị (`compared`), kèm khoảng tin cậy khi 30 <= n < 100 (AD-26).
- AC2: dưới 30 thì `not_enough_data`; màn ghi "chưa đủ dữ liệu (X/30)" với X ở `meta.cells[market.cell_id].n_by_measure`.
- AC3: lương công bố (quy về VND một tháng) so với P25 đến P75 khi từ 30 tin có lương; dưới đó `not_enough_data` và X là số tin có lương.
- AC4: tin không ghi lương là `not_stated` với câu trung tính `salary_not_stated`, không phải dấu hiệu.
- AC5: mục `ready` luôn có mã câu `comparisons_not_verdict`.
"""

from datetime import date
from typing import Any

import pytest
from fastapi.testclient import TestClient
from posting_samples import POSTING_SKILLS, csv

from haido_api.main import app
from haido_api.posting_match import MarketSample, build_market, convert_salary
from haido_api.schemas.posting import (
    PostingCheckData,
    PostingFacts,
    PostingFxRate,
    PostingSalary,
)
from haido_core.domain.envelope import CellMeta, Envelope

URL = "/api/v1/posting-check"
DAY = date(2026, 11, 3)
FX = PostingFxRate(rate=25_000, unit="vnd_per_usd", fx_version="fx-test")


def _cell(years: int, skills: int, salary: int) -> CellMeta:
    n = max(years, skills, salary)
    by = {"experience_years": years, "skill_count": skills, "salary": salary}
    return CellMeta(n=n, fallback_label=None, seniority_mix={}, n_by_measure=by, insufficient_by_measure={k: v < 30 for k, v in by.items()})


def _market(sample: MarketSample, facts: PostingFacts, skills: list[str]) -> Any:
    cell = _cell(sum(sample.experience_years.values()), sum(sample.skill_count.values()), sum(sample.salary_vnd_month.values()))
    return build_market(
        cell_id="vn.backend.junior", cell=cell, sample=sample, facts=facts, posting_skills=skills,
        snapshot_date=DAY, min_sample=30, ci_below_n=100, fx=FX,
    )


SKILLS_8 = ["a1", "a2", "a3", "a4", "a5", "a6", "a7", "a8"]
VND = PostingSalary(min=10_000_000, max=18_000_000, currency="vnd", period="month")
SAL_30 = {8_000_000.0: 10, 12_000_000.0: 10, 20_000_000.0: 10}


# ------------------------------------------------------------------------------------------ AC1, AC2 (#240)


def test_fr30_gh125_ac1_tu_30_tin_so_nam_va_so_ky_nang_la_phan_vi_kem_khoang_tin_cay() -> None:
    sample = MarketSample(experience_years={0: 10, 1: 10, 2: 10}, skill_count={3: 15, 8: 15}, salary_vnd_month={})
    market = _market(sample, PostingFacts(years_min=1), SKILLS_8 + ["a1"])  # mã trùng đếm một lần: 8 kỹ năng
    assert market.years.state == "compared" and market.years.percentile.value == 50  # (10 + 10/2) / 30
    assert market.skill_count.state == "compared" and market.skill_count.percentile.value == 75  # (15 + 15/2) / 30
    for part in (market.years, market.skill_count):
        assert part.percentile.kind == "percentile" and part.percentile.cell_id == "vn.backend.junior"
        assert part.ci_low is not None and part.ci_high is not None  # AD-26: 30 <= n < 100
        assert part.ci_low.value <= part.percentile.value <= part.ci_high.value


def test_ad26_gh125_ac1_tu_100_tin_khong_co_khoang_tin_cay() -> None:
    sample = MarketSample(experience_years={1: 100}, skill_count={8: 120}, salary_vnd_month={})
    market = _market(sample, PostingFacts(years_min=1), SKILLS_8)
    assert market.years.percentile.value == 50 and market.years.ci_low is None and market.years.ci_high is None
    assert market.skill_count.ci_low is None


def test_fr30_gh125_ac2_duoi_30_tin_moi_so_sanh_la_chua_du_du_lieu() -> None:
    sample = MarketSample(experience_years={1: 29}, skill_count={8: 29}, salary_vnd_month={})
    market = _market(sample, PostingFacts(years_min=1), SKILLS_8)
    for part in (market.years, market.skill_count):
        assert part.state == "not_enough_data"
        assert part.percentile.display == "null_data" and part.percentile.value is None
        assert part.ci_low is None and part.ci_high is None


def test_fr30_gh125_tin_khong_ghi_so_nam_la_not_stated() -> None:
    sample = MarketSample(experience_years={1: 40}, skill_count={8: 40}, salary_vnd_month={})
    market = _market(sample, PostingFacts(), SKILLS_8)
    assert market.years.state == "not_stated" and market.years.percentile is None


def test_ad22_gh125_phan_bo_lech_n_by_measure_la_loi_cua_nguon() -> None:
    sample = MarketSample(experience_years={1: 40}, skill_count={8: 40}, salary_vnd_month={})
    cell = _cell(41, 40, 0)
    with pytest.raises(ValueError, match="experience_years"):
        build_market(
            cell_id="vn.x", cell=cell, sample=sample, facts=PostingFacts(), posting_skills=[], snapshot_date=DAY,
            min_sample=30, ci_below_n=100, fx=None,
        )


# ------------------------------------------------------------------------------------------ AC3, AC4 (#241)


@pytest.mark.parametrize(
    ("salary", "position"),
    [
        (PostingSalary(min=5_000_000, max=7_000_000, currency="vnd", period="month"), "below"),
        (VND, "within"),
        (PostingSalary(min=25_000_000, max=None, currency="vnd", period="month"), "above"),
    ],
)
def test_fr30_dec10_gh125_ac3_luong_so_voi_khoang_giua_p25_p75(salary: PostingSalary, position: str) -> None:
    sample = MarketSample(experience_years={}, skill_count={8: 30}, salary_vnd_month=SAL_30)
    market = _market(sample, PostingFacts(salary=salary), SKILLS_8)
    assert market.salary.state == "compared" and market.salary.position == position
    assert (market.salary.low.value, market.salary.high.value) == (8_000_000, 20_000_000)  # P25, P75 kiểu 7 trên 30 tin
    assert market.salary.note is None


def test_fr30_gh125_ac3_duoi_30_tin_co_luong_la_chua_du_du_lieu_kem_luong_quy_doi() -> None:
    sample = MarketSample(experience_years={}, skill_count={8: 30}, salary_vnd_month={10_000_000.0: 9})
    market = _market(sample, PostingFacts(salary=VND), SKILLS_8)
    assert market.salary.state == "not_enough_data" and market.salary.position is None
    assert market.salary.low.display == "null_data" and market.salary.high.display == "null_data"
    assert market.salary.converted.min_vnd_month == 10_000_000 and market.salary.converted.fx is None


def test_ad10_gh125_quy_doi_usd_theo_ty_gia_va_luong_nam_chia_12() -> None:
    usd = convert_salary(PostingFacts(salary=PostingSalary(min=1000, max=1500, currency="usd", period="month")), FX)
    assert usd is not None and (usd.min_vnd_month, usd.max_vnd_month, usd.fx) == (25_000_000, 37_500_000, FX)
    year = convert_salary(PostingFacts(salary=PostingSalary(min=None, max=180_000_000, currency="vnd", period="year")), None)
    assert year is not None and (year.min_vnd_month, year.max_vnd_month) == (None, 15_000_000)
    with pytest.raises(ValueError):
        convert_salary(PostingFacts(salary=PostingSalary(min=1000, max=None, currency="usd", period="month")), None)


def test_fr31_gh125_ac4_tin_khong_ghi_luong_la_su_that_trung_tinh() -> None:
    sample = MarketSample(experience_years={}, skill_count={8: 30}, salary_vnd_month=SAL_30)
    salary = _market(sample, PostingFacts(), SKILLS_8).salary
    assert salary.state == "not_stated" and salary.note == "salary_not_stated"
    assert salary.position is None and salary.low is None and salary.converted is None
    non_numeric = _market(sample, PostingFacts(salary_non_numeric=True), SKILLS_8).salary
    assert non_numeric.state == "not_numeric" and non_numeric.note is None


# ------------------------------------------------------------------------------------------ AC5 (#242)


def test_fr30_gh125_ac5_muc_ready_luon_co_cau_khong_phai_phan_quyet() -> None:
    sample = MarketSample(experience_years={1: 3}, skill_count={8: 3}, salary_vnd_month={})
    market = _market(sample, PostingFacts(), SKILLS_8)
    assert market.status == "ready" and market.note == "comparisons_not_verdict"


# ------------------------------------------------------------------------------------------ qua API giả


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def _check(client: TestClient, **params: str) -> dict[str, Any]:
    resp = client.get(URL, params={"role": "backend", "skills": csv(POSTING_SKILLS), **params})
    assert resp.status_code == 200, resp.text
    body: dict[str, Any] = resp.json()
    parsed = Envelope[PostingCheckData].model_validate(body)
    assert parsed.data.check_against_meta(parsed.meta) == []  # trạng thái khớp cỡ mẫu của từng thước
    return body


def test_fr30_gh125_ac2_ac3_api_o_junior_chua_du_so_nam_va_luong_x_nam_o_meta(client: TestClient) -> None:
    body = _check(client, level="junior", years_min="1", salary_min="10000000", salary_max="18000000",
                  salary_currency="vnd", salary_period="month")  # fmt: skip
    market, cells = body["data"]["market"], body["meta"]["cells"]
    assert market["status"] == "ready" and market["cell_id"] == "vn.backend.junior"
    by = cells[market["cell_id"]]["n_by_measure"]
    assert market["years"]["state"] == "not_enough_data" and by["experience_years"] == 24  # "chưa đủ dữ liệu (24/30)"
    assert market["salary"]["state"] == "not_enough_data" and by["salary"] == 9  # "(9/30 tin ghi lương)"
    assert market["skill_count"]["state"] == "compared" and market["skill_count"]["ci_low"] is not None  # 32 tin: có khoảng
    assert market["note"] == "comparisons_not_verdict"


def test_fr30_gh125_ac1_ac3_api_o_rong_du_mau_so_sanh_ca_ba(client: TestClient) -> None:
    body = _check(client, level="intern", years_min="2", salary_min="1000", salary_max="1500", salary_currency="usd",
                  salary_period="month")  # fmt: skip
    market = body["data"]["market"]
    assert market["cell_id"] == "vn.backend"  # intern quay về ô mọi cấp, nhãn ở meta
    assert body["meta"]["cells"]["vn.backend"]["fallback_label"]
    assert market["years"]["state"] == "compared" and market["years"]["ci_low"] is None  # 110 tin: không khoảng
    assert market["skill_count"]["state"] == "compared"
    assert market["salary"]["state"] == "compared" and market["salary"]["converted"]["fx"]["unit"] == "vnd_per_usd"
    assert market["salary"]["position"] in {"below", "within", "above"}


def test_fr31_gh125_ac4_api_tin_khong_ghi_luong(client: TestClient) -> None:
    salary = _check(client, level="junior")["data"]["market"]["salary"]
    assert salary["state"] == "not_stated" and salary["note"] == "salary_not_stated"


def test_ad22_gh125_api_tat_dinh_cung_query_cung_so(client: TestClient) -> None:
    params = {"level": "junior", "years_min": "1"}
    assert _check(client, **params)["data"]["market"] == _check(client, **params)["data"]["market"]
