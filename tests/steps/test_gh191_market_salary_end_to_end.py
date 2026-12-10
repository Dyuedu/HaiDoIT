"""AD-7, AD-17 — lương đã lưu ở `ingest` làm `market.salary` của #125 và dấu hiệu D3 của #126 đánh giá được khi ô đủ tin ghi lương (#191)."""

from datetime import date

from haido_api.posting_market_signs import market_sign_inputs
from haido_api.posting_match import MarketSample, build_market
from haido_api.schemas.posting import PostingFacts, PostingSalary
from haido_api.stat_market import _distribution_rows
from haido_core.domain.display_policy import DisplayState
from haido_core.domain.envelope import CellMeta
from tests.steps.conftest import Env, S

JD = "Yêu cầu\nPython, Docker."
CELL = "vn.backend.junior"


def _run(env: Env, scraper_db, salaries: list[str | None]) -> MarketSample:
    urls = []
    for i, text in enumerate(salaries):
        scraper_db.job(f"u{i}", "topcv", title="Junior Backend Developer", company=f"Cty {i}", location="Hà Nội", description=JD, salary=text)
        urls.append(f"u{i}")
    scraper_db.day("topcv", S, urls)
    env.ingest()
    env.lifecycle()
    env.aggregate()
    with env.write.connect() as conn:
        hist = _distribution_rows(conn, date.fromisoformat(S), "backend", "junior")
    return MarketSample(hist.get("experience_years", {}), hist.get("skill_count", {}), hist.get("salary", {}))


def _market(sample: MarketSample, facts: PostingFacts):
    by = {"experience_years": sum(sample.experience_years.values()), "skill_count": sum(sample.skill_count.values()), "salary": sum(sample.salary_vnd_month.values())}
    cell = CellMeta(n=40, fallback_label=None, seniority_mix={}, n_by_measure=by, insufficient_by_measure={k: v < 30 for k, v in by.items()})
    return build_market(
        cell_id=CELL, cell=cell, sample=sample, facts=facts, posting_skills=["python"], snapshot_date=date.fromisoformat(S),
        min_sample=30, ci_below_n=100, fx=None,
    )


def test_ad17_gh191_o_du_30_tin_ghi_luong_thi_market_salary_va_d3_danh_gia_duoc(env: Env, scraper_db) -> None:
    sample = _run(env, scraper_db, ["10 - 14 triệu"] * 10 + ["15 - 25 triệu"] * 10 + ["Từ 30 triệu"] * 10 + ["Thỏa thuận"] * 2)
    assert sum(sample.salary_vnd_month.values()) == 30
    facts = PostingFacts(salary=PostingSalary(min=11_000_000, max=13_000_000, currency="vnd", period="month"))
    market = _market(sample, facts)
    assert market.salary.state == "compared"  # trước #191 luôn là not_enough_data (0/30)
    assert market.salary.low.value is not None and market.salary.high.value is not None
    assert market.salary.low.value <= 12_000_000 <= market.salary.high.value  # 12 triệu của tin nằm trong khoảng giữa của ô
    signs = market_sign_inputs(sample, cell_id=CELL, min_sample=30, facts=facts, fx=None)
    assert signs.p25_salary is not None and signs.p25_salary.display is DisplayState.SHOWN  # D3 có số P25 lương của ô
    assert signs.salary_ceiling_vnd_month == 13_000_000 and signs.salary_compared_vnd_month == 12_000_000  # trần tin ghi; trung điểm để so


def test_ad17_gh191_o_duoi_30_tin_ghi_luong_van_chua_du_du_lieu(env: Env, scraper_db) -> None:
    sample = _run(env, scraper_db, ["10 - 14 triệu"] * 29 + ["Thỏa thuận"] * 5)
    assert sum(sample.salary_vnd_month.values()) == 29
    market = _market(sample, PostingFacts(salary=PostingSalary(min=11_000_000, max=13_000_000, currency="vnd", period="month")))
    assert market.salary.state == "not_enough_data"
    signs = market_sign_inputs(sample, cell_id=CELL, min_sample=30, facts=PostingFacts(), fx=None)
    assert signs.p25_salary is not None and signs.p25_salary.display is DisplayState.NULL_DATA
