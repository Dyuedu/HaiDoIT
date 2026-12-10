"""#191 (DEC-10 #136) — lương ở màn Soi tin (#125, #126): trung vị, cùng luật mỗi tin, không trung bình.

- `market.salary` có thêm `median` (P50, cùng hàm `salary_percentiles` với `low`, `high` và thang cấp bậc).
- Lương của tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`haido_core/domain/salary.py`, người dùng chốt
  2026-12-10): "A - B" là trung điểm, "Từ A" là A, "Tới X" hoặc "0 - X" là X * `upto_factor` (đọc ở `[salary]` của `config/rules.toml`).
  Vị trí thấp hơn/trong/cao hơn là giá trị ấy so với P25 đến P75 (biên tính là trong). `converted` vẫn ghi số tin đã nêu; giá trị so sánh
  là `compared_vnd_month` (null khi không so). Lương 0 là không có số (`not_numeric`).
- D3 của #126 bắn theo giá trị so sánh; `salary_ceiling_vnd_month` vẫn là mức cao nhất tin ghi, `compared_vnd_month` là mức đã dùng để so.
"""

from datetime import date

import pytest

from haido_api.posting_market_signs import market_sign_inputs
from haido_api.posting_match import MarketSample, build_market, posting_salary_value
from haido_api.posting_warnings import MarketSignInputs, sign_d3
from haido_api.schemas.posting import PostingFacts, PostingSalary
from haido_core.config import load_rules
from haido_core.domain.envelope import CellMeta

CELL = "vn.backend.junior"
TR = 1_000_000
SAL_30 = {8.0 * TR: 10, 12.0 * TR: 10, 20.0 * TR: 10}  # P25 8, P50 12, P75 20 (triệu)


def _market(salary: dict[float, int], facts: PostingFacts, **kw: object):
    n = sum(salary.values())
    cell = CellMeta(
        n=30, fallback_label=None, seniority_mix={}, n_by_measure={"experience_years": 0, "skill_count": 30, "salary": n},
        insufficient_by_measure={"experience_years": True, "skill_count": False, "salary": n < 30},
    )
    return build_market(
        cell_id=CELL, cell=cell, sample=MarketSample({}, {5.0: 30}, salary), facts=facts, posting_skills=[],
        snapshot_date=date(2026, 12, 10), min_sample=30, ci_below_n=100, fx=None, **kw,  # type: ignore[arg-type]
    ).salary


def _sal(**kw: object) -> PostingFacts:
    return PostingFacts(salary=PostingSalary(currency="vnd", period="month", **kw))  # type: ignore[arg-type]


def test_gh191_median_la_p50_cua_cung_phan_bo_khi_du_30() -> None:
    s = _market(SAL_30, _sal(min=10 * TR, max=15 * TR))
    assert s.state == "compared"
    assert (s.low.value, s.median.value, s.high.value) == (8 * TR, 12 * TR, 20 * TR)
    assert s.median.kind.value == "percentile" and s.median.display.value == "shown" and s.median.cell_id == CELL


def test_gh191_median_la_null_data_khi_duoi_30() -> None:
    s = _market({10.0 * TR: 9}, _sal(min=10 * TR, max=15 * TR))
    assert s.state == "not_enough_data" and s.median.display.value == "null_data" and s.median.value is None


def test_gh191_khong_co_trung_binh_va_khong_co_median_khi_khong_so_sanh() -> None:
    assert set(type(_market(SAL_30, _sal(min=1 * TR, max=2 * TR))).model_fields) == {
        "state", "position", "low", "median", "high", "compared_vnd_month", "converted", "note"
    }
    assert _market(SAL_30, PostingFacts()).median is None


def _conv(**kw: object):
    from haido_api.posting_match import convert_salary

    return convert_salary(_sal(**kw), None)


@pytest.mark.parametrize(
    ("kw", "expected"),
    [
        ({"min": 5 * TR, "max": 9 * TR}, 7 * TR),  # khoảng: trung điểm
        ({"min": 5 * TR, "max": 8 * TR + 1}, 6_500_001),  # nửa lên: 6.500.000,5
        ({"min": 21 * TR, "max": None}, 21 * TR),  # "Từ 21 triệu"
        ({"min": None, "max": 40 * TR}, 36 * TR),  # "Tới 40 triệu"
        ({"min": 0, "max": 40 * TR}, 36 * TR),  # "0 - 40 triệu"
        ({"min": 12 * TR, "max": 12 * TR}, 12 * TR),
        ({"min": None, "max": 0}, None),  # "Tới 0": không có số
        ({"min": 0, "max": 0}, None),
        ({"min": 0, "max": None}, None),
    ],
)
def test_gh191_gia_tri_so_sanh_cua_tin_theo_luat_moi_tin(kw: dict[str, int | None], expected: int | None) -> None:
    assert posting_salary_value(_conv(**kw)) == expected


def test_gh191_gia_tri_so_sanh_theo_nam_va_usd_quy_doi_truoc() -> None:
    from haido_api.posting_match import convert_salary
    from haido_api.schemas.posting import PostingFxRate

    fx = PostingFxRate(rate=25_000, unit="vnd_per_usd", fx_version="fx-test")
    usd = convert_salary(PostingFacts(salary=PostingSalary(currency="usd", period="month", min=1000, max=2000)), fx)
    assert posting_salary_value(usd) == 37_500_000  # (25tr + 50tr) / 2
    year = convert_salary(PostingFacts(salary=PostingSalary(currency="vnd", period="year", min=None, max=240 * TR)), None)
    assert posting_salary_value(year) == 18 * TR  # 240/12 = 20 triệu, nhân 0,9


def test_gh191_gia_tri_so_sanh_dung_decimal_nua_len_khong_float() -> None:
    # 0,9 x 5.000.005 = 4.500.004,5: float cho 4.500.004,499999...; Decimal nửa lên cho 4.500.005.
    assert posting_salary_value(_conv(min=None, max=5_000_005)) == 4_500_005
    assert posting_salary_value(_conv(min=None, max=5), upto_factor=0.5) == 3  # 2,5 làm tròn nửa lên


def test_gh191_toi_x_so_o_0_9x_nhu_mau_thi_truong() -> None:
    # Tới 21 triệu: 21 > P75 (20) nếu so nguyên số, nhưng 0,9 x 21 = 18,9 nằm trong khoảng giữa.
    s = _market(SAL_30, _sal(min=None, max=21 * TR))
    assert s.position == "within" and s.compared_vnd_month == 18_900_000
    assert s.converted.max_vnd_month == 21 * TR and s.converted.min_vnd_month is None  # số tin đã nêu, chưa nhân 0,9
    # Tới 8,5 triệu: nằm trong khoảng nếu so nguyên số, nhưng 0,9 x 8,5 = 7,65 < P25 (8).
    assert _market(SAL_30, _sal(min=None, max=int(8.5 * TR))).position == "below"


def test_gh191_can_duoi_0_la_toi_x() -> None:
    # "0 - 8,5 triệu" như "Tới 8,5 triệu": 7,65 < P25 (8) là thấp hơn (nếu coi là khoảng thì 4,25, cũng thấp hơn); ca 0 - 23 phân biệt
    # hai cách đọc: "Tới" cho 20,7 > P75 (20) là cao hơn, còn trung điểm 11,5 sẽ là trong.
    s = _market(SAL_30, _sal(min=0, max=int(8.5 * TR)))
    assert s.position == "below" and s.compared_vnd_month == 7_650_000
    s2 = _market(SAL_30, _sal(min=0, max=23 * TR))
    assert s2.position == "above" and s2.compared_vnd_month == 20_700_000  # trung điểm 11,5 sẽ là trong


def test_gh191_khoang_la_trung_diem_khong_phai_giao_khoang() -> None:
    s = _market(SAL_30, _sal(min=5 * TR, max=9 * TR))  # khoảng giao khoảng giữa, nhưng trung điểm 7 < P25 (8)
    assert s.position == "below" and s.compared_vnd_month == 7 * TR
    assert _market(SAL_30, _sal(min=21 * TR, max=30 * TR)).position == "above"
    s3 = _market(SAL_30, _sal(min=21 * TR, max=None))  # "Từ 21 triệu" là 21
    assert s3.position == "above" and s3.compared_vnd_month == 21 * TR


@pytest.mark.parametrize(("value", "position"), [(8 * TR, "within"), (20 * TR, "within"), (8 * TR - 1, "below"), (20 * TR + 1, "above")])
def test_gh191_bien_p25_p75_tinh_la_trong(value: int, position: str) -> None:
    s = _market(SAL_30, _sal(min=value, max=value))
    assert s.position == position and s.compared_vnd_month == value


def test_gh191_compared_vnd_month_chi_co_khi_so_sanh() -> None:
    assert _market(SAL_30, _sal(min=5 * TR, max=9 * TR)).compared_vnd_month == 7 * TR
    for salary, facts in (({10.0 * TR: 29}, _sal(min=10 * TR, max=12 * TR)), (SAL_30, PostingFacts()), (SAL_30, PostingFacts(salary_non_numeric=True))):
        assert _market(salary, facts).compared_vnd_month is None


def test_gh191_dung_30_tin_ghi_luong_thi_so_sanh_29_thi_chua_du() -> None:
    facts = _sal(min=10 * TR, max=12 * TR)
    assert _market({10.0 * TR: 30}, facts).state == "compared"
    s = _market({10.0 * TR: 29}, facts)
    assert s.state == "not_enough_data" and s.position is None and s.compared_vnd_month is None and s.converted is not None


@pytest.mark.parametrize("kw", [{"min": None, "max": 0}, {"min": 0, "max": 0}, {"min": 0, "max": None}])
def test_gh191_luong_0_la_khong_co_so_khong_phai_thap_hon(kw: dict[str, int | None]) -> None:
    s = _market(SAL_30, _sal(**kw))
    assert s.state == "not_numeric" and s.position is None and s.converted is None and s.compared_vnd_month is None
    assert _market({10.0 * TR: 9}, _sal(**kw)).state == "not_numeric"  # kể cả khi ô chưa đủ mẫu


def test_gh191_he_so_toi_x_doc_tu_cau_hinh_khong_phai_so_cung() -> None:
    assert load_rules().salary.upto_factor == 0.9
    facts = _sal(min=None, max=20 * TR)
    assert _market(SAL_30, facts, upto_factor=0.5).position == "within"  # 10 triệu
    assert _market(SAL_30, facts, upto_factor=0.3).position == "below"  # 6 triệu < P25
    assert _market(SAL_30, facts).position == "within"  # mặc định là hệ số của cấu hình (18 triệu)


def _signs(facts: PostingFacts, **kw: object):
    return market_sign_inputs(MarketSample({}, {5.0: 30}, SAL_30), cell_id=CELL, min_sample=30, facts=facts, fx=None, **kw)  # type: ignore[arg-type]


def test_gh191_d3_tran_la_muc_tin_ghi_con_gia_tri_so_la_0_9x() -> None:
    got = _signs(_sal(min=None, max=10 * TR))
    assert got.salary_ceiling_vnd_month == 10 * TR and got.salary_compared_vnd_month == 9 * TR  # trần tin ghi không đổi
    got = _signs(_sal(min=None, max=10 * TR), upto_factor=0.5)
    assert (got.salary_ceiling_vnd_month, got.salary_compared_vnd_month) == (10 * TR, 5 * TR)
    rng = _signs(_sal(min=8 * TR, max=10 * TR))
    assert (rng.salary_ceiling_vnd_month, rng.salary_compared_vnd_month) == (10 * TR, 9 * TR)  # khoảng: trần là cận trên, so ở trung điểm
    assert _signs(_sal(min=21 * TR, max=None)).salary_ceiling_vnd_month == 21 * TR


def test_gh191_d3_luong_0_khong_co_gia_tri_so() -> None:
    got = _signs(_sal(min=None, max=0))
    assert got.salary_compared_vnd_month is None


def _fire(facts: PostingFacts, sign_inputs: MarketSignInputs):
    return sign_d3(facts, 99, sign_inputs)


def test_gh191_d3_ban_theo_gia_tri_so_sanh_va_ghi_ca_hai_so() -> None:
    # Tới 8,5 triệu: trần tin ghi 8,5 > P25 (8) nhưng giá trị so 7,65 <= P25: D3 bắn, fact mang cả hai.
    facts = _sal(min=None, max=int(8.5 * TR))
    sign = _fire(facts, _signs(facts))
    assert sign.status == "triggered"
    assert sign.fact.salary_ceiling_vnd_month == 8_500_000 and sign.fact.compared_vnd_month == 7_650_000
    # Từ 8,2 triệu tới 8,4: trần 8,4 > P25 (8), trung điểm 8,3 > P25: không bắn.
    facts = _sal(min=int(8.2 * TR), max=int(8.4 * TR))
    assert _fire(facts, _signs(facts)).status == "not_triggered"
    # Khoảng 6 - 12: trần 12 > P25 (8) nhưng trung điểm 9 > P25: không bắn; 5 - 9: trần 9 > P25, trung điểm 7 <= P25: bắn.
    assert _fire(_sal(min=6 * TR, max=12 * TR), _signs(_sal(min=6 * TR, max=12 * TR))).status == "not_triggered"
    assert _fire(_sal(min=5 * TR, max=9 * TR), _signs(_sal(min=5 * TR, max=9 * TR))).status == "triggered"


def test_gh191_d3_luong_0_la_khong_co_luong_so() -> None:
    facts = _sal(min=None, max=0)
    sign = _fire(facts, _signs(facts))
    assert (sign.status, sign.reason) == ("not_evaluable", "no_numeric_salary")


def test_gh191_d3_thieu_gia_tri_so_sanh_la_khong_du_du_lieu() -> None:
    facts = _sal(min=None, max=5 * TR)
    sign = _fire(facts, MarketSignInputs(p75_skill_count=_signs(facts).p75_skill_count, p25_salary=_signs(facts).p25_salary, salary_ceiling_vnd_month=5 * TR))
    assert (sign.status, sign.reason) == ("not_evaluable", "not_enough_data")


@pytest.mark.parametrize("name", ["backend.junior-market", "backend.intern-market"])
def test_gh191_fake_api_posting_check_co_median_va_gia_tri_so_sanh(name: str) -> None:
    from fastapi.testclient import TestClient

    from haido_api.main import app

    params = {"role": "backend", "level": "junior" if "junior" in name else "intern", "skills": "java,sql", "years_min": "1",
              "salary_min": "10000000", "salary_max": "18000000", "salary_currency": "vnd", "salary_period": "month"}
    body = TestClient(app).get("/api/v1/posting-check", params=params).json()
    sal = body["data"]["market"]["salary"]
    assert "median" in sal and sal["median"]["kind"] == "percentile"
    assert sal["compared_vnd_month"] == (14_000_000 if sal["state"] == "compared" else None)


def test_gh191_fake_market_dung_luat_da_tiem_khong_doc_lai_cau_hinh() -> None:
    import inspect

    from haido_api import fake_market

    source = inspect.getsource(fake_market.FakeMarket.posting_check)
    assert "load_rules" not in source


def test_gh191_schema_compared_vnd_month_nhat_quan_voi_trang_thai() -> None:
    from pydantic import ValidationError

    from haido_api.schemas.posting import PostingSalaryComparison

    ok = _market(SAL_30, _sal(min=5 * TR, max=9 * TR))
    data = ok.model_dump(mode="json")
    PostingSalaryComparison.model_validate(data)
    for bad in (None, 0):
        with pytest.raises(ValidationError):
            PostingSalaryComparison.model_validate({**data, "compared_vnd_month": bad})
    hidden = _market({10.0 * TR: 9}, _sal(min=10 * TR, max=12 * TR)).model_dump(mode="json")
    with pytest.raises(ValidationError):
        PostingSalaryComparison.model_validate({**hidden, "compared_vnd_month": 11 * TR})
    stated = _market(SAL_30, PostingFacts()).model_dump(mode="json")
    with pytest.raises(ValidationError):
        PostingSalaryComparison.model_validate({**stated, "compared_vnd_month": 1})
