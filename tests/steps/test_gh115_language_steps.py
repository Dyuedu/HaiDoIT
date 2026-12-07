"""AD-4, AD-11 — ingest ghi `languages` của tin (#176) và aggregate ghi `stat_language_shares` (#177, #115).

Văn bản JD chỉ nằm trong bộ nhớ lúc ingest: kho chỉ nhận `{"english": "plus", ...}` (AD-11).
"""

import json
from dataclasses import replace

from haido_core.config import load_classify_config
from haido_core.steps.ingest import ingest_snapshot
from tests.steps.conftest import Env, S


def _languages(env: Env) -> dict[str, dict[str, str] | None]:
    rows = env.query(
        "SELECT p.source_url, f.languages FROM haido.job_posting_facts f JOIN haido.job_postings p ON p.id = f.posting_id"
    )
    return {url: langs for url, langs in rows}


def _seed(env: Env, scraper_db) -> None:
    scraper_db.job("a-req", "topcv", title="Junior Backend Developer", location="Hà Nội",
                   description="Yêu cầu\nTiếng Anh giao tiếp tốt\nƯu tiên có tiếng Nhật N3")
    scraper_db.job("b-plus", "topcv", title="Junior Backend Developer", location="Hà Nội",
                   description="Yêu cầu\nBiết Java\nƯu tiên:\n- IELTS 6.0")
    scraper_db.job("c-none", "topcv", title="Junior Backend Developer", location="Hà Nội",
                   description="Yêu cầu\nBiết Java, làm việc với khách hàng Nhật Bản")
    scraper_db.job("d-notext", "topcv", title="Junior Backend Developer", location="Hà Nội", description=None)
    scraper_db.job("e-senior", "topcv", title="Senior Backend Developer", location="Hà Nội",
                   description="Yêu cầu\nTiếng Anh tốt\nTiếng Nhật N2")
    scraper_db.day("topcv", S, ["a-req", "b-plus", "c-none", "d-notext", "e-senior"])


def test_ad11_gh176_ingest_luu_languages_theo_tung_tin(env: Env, scraper_db) -> None:
    _seed(env, scraper_db)
    env.ingest()
    got = _languages(env)
    assert got["a-req"] == {"english": "required", "japanese": "plus"}
    assert got["b-plus"] == {"english": "plus", "japanese": "absent"}  # điểm cộng không thành bắt buộc
    assert got["c-none"] == {"english": "absent", "japanese": "absent"}  # không nhắc phân biệt được với bắt buộc
    assert got["d-notext"] is None  # không có JD thì không quét: NULL, không phải absent


def test_ad11_gh176_kho_khong_chua_van_ban_jd_trong_cot_languages(env: Env, scraper_db) -> None:
    _seed(env, scraper_db)
    env.ingest()
    blob = json.dumps(_languages(env), ensure_ascii=False)
    for fragment in ("giao tiếp", "Java", "khách hàng"):
        assert fragment not in blob
    assert all(set(v) <= {"english", "japanese"} for v in _languages(env).values() if v)


def test_gh176_doi_classify_version_thi_quet_lai_ngoai_ngu_cua_cua_so(env: Env, scraper_db) -> None:
    _seed(env, scraper_db)
    old = replace(load_classify_config(), version="classify-cu")
    ingest_snapshot(S, reader=env.reader, engine=env.write, rules=env.rules, classify=old)
    with env.write.begin() as conn:  # dữ kiện của luật cũ chưa có languages
        conn.exec_driver_sql("ALTER TABLE haido.job_posting_facts DISABLE TRIGGER USER")
        conn.exec_driver_sql("UPDATE haido.job_posting_facts SET languages = NULL")
        conn.exec_driver_sql("ALTER TABLE haido.job_posting_facts ENABLE TRIGGER USER")
    later = "2026-11-04"
    scraper_db.day("topcv", later, ["a-req"])
    env.ingest(later)
    rows = dict(
        env.query(
            "SELECT p.source_url, f.languages FROM haido.job_posting_facts f JOIN haido.job_postings p ON p.id = f.posting_id "
            "WHERE f.snapshot_id = :d",
            d=later,
        )
    )
    assert rows["a-req"] == {"english": "required", "japanese": "plus"}
    assert rows["b-plus"] == {"english": "plus", "japanese": "absent"}


def _shares(env: Env) -> dict[tuple[str, str], tuple[int, int, int]]:
    rows = env.query(
        "SELECT role, language, n_required, n_plus, n_scanned FROM haido.stat_language_shares WHERE snapshot_id = :d", d=S
    )
    return {(r.role, r.language): (r.n_required, r.n_plus, r.n_scanned) for r in rows}


def test_ad7_gh177_aggregate_ghi_ty_trong_ngoai_ngu_cua_o_entry_toan_quoc(env: Env, scraper_db) -> None:
    _seed(env, scraper_db)
    env.ingest()
    env.lifecycle()
    env.aggregate()
    got = _shares(env)
    # entry = a-req, b-plus, c-none (đã quét), d-notext (chưa quét); e-senior không thuộc entry
    assert got[("backend", "english")] == (1, 1, 3)
    assert got[("backend", "japanese")] == (0, 1, 3)
    assert {role for role, _ in got} >= {"backend"}
    assert all(lang in ("english", "japanese") for _, lang in got)
    [cell] = env.query(
        "SELECT n FROM haido.stat_cells WHERE snapshot_id = :d AND role = 'backend' AND seniority = 'entry' AND years = 'any' AND scope = 'vn'",
        d=S,
    )
    assert cell.n == 4  # n_scanned (3) <= n (4)
    cfg = {r.config_version for r in env.query("SELECT config_version FROM haido.stat_language_shares")}
    assert cfg == {env.rules.config_version}


def test_gh177_aggregate_chay_lai_ra_cung_hang_va_khong_dem_languages_cua_luat_cu(env: Env, scraper_db) -> None:
    _seed(env, scraper_db)
    old = replace(load_classify_config(), version="classify-cu")
    ingest_snapshot(S, reader=env.reader, engine=env.write, rules=env.rules, classify=old)
    env.lifecycle()
    env.aggregate()
    assert _shares(env)[("backend", "english")][2] == 0  # languages của luật khác phiên bản không vào mẫu số
    env.aggregate()
    assert _shares(env)[("backend", "english")][2] == 0


def test_gh177_publish_giu_nguyen_bang_ngoai_ngu_va_snapshot_chot_khong_ghi_lai(env: Env, scraper_db) -> None:
    _seed(env, scraper_db)
    env.ingest()
    env.lifecycle()
    env.aggregate()
    before = _shares(env)
    env.publish()
    assert _shares(env) == before
