"""AD-4, AD-7 — bước `aggregate` ghi `stat_posting_distributions` (#125, #240) cùng transaction với các bảng stat_* khác."""

from tests.steps.conftest import Env, S

PY_DOCKER = "Yêu cầu\nPython, Docker."
PY_ONLY = "Yêu cầu\nPython."


def _seed(env: Env, scraper_db, years: list[str | None], *, title: str = "Junior Backend Developer") -> None:
    urls = []
    for i, y in enumerate(years):
        url = f"p{i}"
        scraper_db.job(
            url,
            "topcv",
            title=title,
            company=f"Cty {i}",
            location="Hà Nội",
            description=PY_DOCKER if i % 2 == 0 else PY_ONLY,
            years_experience_min=y,
        )
        urls.append(url)
    scraper_db.day("topcv", S, urls)
    env.ingest()
    env.lifecycle()


def _dist(env: Env) -> dict[tuple[str, str, str], dict[float, int]]:
    rows = env.query(
        "SELECT role, seniority, measure, value, n FROM haido.stat_posting_distributions WHERE snapshot_id = :d "
        "AND branch = 'all' AND years = 'any' AND scope = 'vn'",
        d=S,
    )
    out: dict[tuple[str, str, str], dict[float, int]] = {}
    for r in rows:
        out.setdefault((r.role, r.seniority, r.measure), {})[r.value] = r.n
    return out


def test_ad4_gh240_aggregate_ghi_phan_bo_so_nam_va_so_ky_nang_cua_o(env: Env, scraper_db) -> None:
    _seed(env, scraper_db, ["1"] * 10 + ["2"] * 10 + [None] * 12)  # 32 cụm, 20 ghi số năm
    result = env.aggregate()
    got = _dist(env)
    assert got[("backend", "junior", "experience_years")] == {1.0: 10, 2.0: 10}
    assert got[("backend", "junior", "skill_count")] == {2.0: 16, 1.0: 16}
    assert got[("backend", "entry", "experience_years")] == {1.0: 10, 2.0: 10}
    assert ("backend", "junior", "salary") not in got  # tin của hạt giống này không có chữ lương, nên không có hàng lương (#191 làm có lương: test_gh191_aggregate_salary_step.py)
    assert result.posting_distributions == sum(len(h) for h in got.values())
    scanned = {
        (r.role, r.seniority): r.n_scanned
        for r in env.query(
            "SELECT DISTINCT role, seniority, n_scanned FROM haido.stat_skill_rates WHERE snapshot_id = :d AND years = 'any' AND scope = 'vn'",
            d=S,
        )
    }
    for (role, level, measure), hist in got.items():
        if measure == "skill_count":
            assert sum(hist.values()) == scanned[(role, level)], (role, level)  # cùng mẫu số với skill-rates


def test_ad4_gh240_chay_lai_aggregate_ra_cung_hang_va_publish_giu_nguyen(env: Env, scraper_db) -> None:
    _seed(env, scraper_db, ["1", "2", "3", None] * 8)
    env.aggregate()
    before = _dist(env)
    assert before
    env.aggregate()
    assert _dist(env) == before
    env.publish()
    assert _dist(env) == before
