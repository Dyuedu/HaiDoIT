"""#125, #126 (D1, D3) — số của ô cho dấu hiệu, đọc từ cùng phân bố của mục `market`, ở cả nguồn giả và nguồn `stat`."""

from datetime import date

from haido_api.fake_market import FakeMarket
from haido_api.posting_market_signs import market_sign_inputs
from haido_api.posting_match import MarketSample
from haido_api.schemas.posting import PostingFacts, PostingFxRate, PostingSalary
from haido_core.domain.display_policy import DisplayState

CELL = "vn.backend.junior"
FX = PostingFxRate(rate=25_000, unit="vnd_per_usd", fx_version="fx-test")


def _sample(skills: dict[float, int], salary: dict[float, int]) -> MarketSample:
    return MarketSample(experience_years={}, skill_count=skills, salary_vnd_month=salary)


def _facts(**salary: object) -> PostingFacts:
    return PostingFacts(salary=PostingSalary(**salary) if salary else None)  # type: ignore[arg-type]


def test_gh125_p90_p75_so_ky_nang_va_p25_luong_kieu_7_khi_du_mau() -> None:
    sample = _sample({1.0: 10, 2.0: 20, 3.0: 20, 6.0: 10}, {10_000_000.0: 10, 15_000_000.0: 10, 20_000_000.0: 10})
    got = market_sign_inputs(sample, cell_id=CELL, min_sample=30, facts=_facts(min=8_000_000, max=9_000_000, currency="vnd", period="month"), fx=None)
    assert got.p90_skill_count is not None and got.p90_skill_count.value == 6.0
    assert got.p75_skill_count is not None and got.p75_skill_count.value == 3.0
    assert got.p25_salary is not None and got.p25_salary.value == 10_000_000
    assert {s.cell_id for s in (got.p90_skill_count, got.p75_skill_count, got.p25_salary)} == {CELL}
    assert got.salary_ceiling_vnd_month == 9_000_000 and got.salary_compared_vnd_month == 8_500_000  # trần tin ghi; trung điểm để so


def test_gh125_duoi_nguong_mau_la_null_data() -> None:
    got = market_sign_inputs(_sample({2.0: 29}, {10_000_000.0: 9}), cell_id=CELL, min_sample=30, facts=_facts(), fx=None)
    assert got.p90_skill_count is not None and got.p90_skill_count.display is DisplayState.NULL_DATA
    assert got.p90_skill_count.value is None
    assert got.p25_salary is not None and got.p25_salary.display is DisplayState.NULL_DATA
    assert got.salary_ceiling_vnd_month is None and got.salary_compared_vnd_month is None


def test_gh125_luong_tran_quy_doi_cung_phep_voi_market_va_usd_khong_ty_gia_la_none() -> None:
    sample = _sample({2.0: 30}, {})
    year = market_sign_inputs(sample, cell_id=CELL, min_sample=30, facts=_facts(min=1_000, max=None, currency="usd", period="year"), fx=FX)
    assert year.salary_compared_vnd_month == 2_083_333  # "Từ A" so ở A
    assert year.salary_ceiling_vnd_month == 2_083_333  # chỉ có cận dưới: dùng cận dưới; 1000 × 25000 / 12, làm tròn nửa lên
    no_fx = market_sign_inputs(sample, cell_id=CELL, min_sample=30, facts=_facts(min=None, max=1_000, currency="usd", period="month"), fx=None)
    assert no_fx.salary_ceiling_vnd_month is None and no_fx.salary_compared_vnd_month is None


def test_fr31_gh125_ban_gia_danh_gia_d1_o_junior_vi_du_32_tin_da_quet() -> None:
    fake = FakeMarket()
    body = fake.posting_check(
        role="backend",
        level="junior",
        have=(),
        skills=("java", "sql"),
        facts=PostingFacts(company_named=True, duties_described=True),
    )
    d1 = next(s for s in body.data.warnings.signs if s.code == "d1_wide_skills")
    assert d1.status != "not_evaluable" and d1.reason is None
    _ = date  # giữ import cho kiểu ngày khi mở rộng
