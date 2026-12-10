"""FR-31, FR-32, AD-22, AD-11 — dấu hiệu cần kiểm của tin dán (#126; #244, #245, #246, #247).

`haido_api.posting_warnings.build_warnings` dựng mục `warnings` `ready` của `GET /api/v1/posting-check` từ sự kiện đóng của bước một
(mã và số), cấp bậc đã chọn và mục `match`. Mỗi AC của #126 có ít nhất một test ở đây; câu chữ của màn có test ở
`web/tests/fr31-gh126-warning-checklist.test.tsx`.
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from posting_samples import BACKEND_TEXT, CLOUD_TEXT, FEE_TEXT, POSTING_SKILLS, csv

from haido_api.main import app
from haido_api.posting_read import FakePostingReader
from haido_api.posting_warnings import (
    DEFAULT_THRESHOLDS,
    MarketSignInputs,
    build_warnings,
    facts_of_read,
    sign_d2,
)
from haido_api.schemas.posting import (
    CHECKLIST_CODES,
    SIGN_CODES,
    PostingCheckData,
    PostingFacts,
    PostingMatch,
    PostingReadData,
    PostingSalary,
    PostingWarnings,
)
from haido_core.config import load_rules
from haido_core.domain.envelope import Stat

BANNED = ("lừa đảo", "tin giả", "tin ma")  # FR-25/31/47
LEVEL_GROUPS = load_rules().level_groups


def _read(text: str) -> PostingReadData:
    return FakePostingReader().read(text).data


def _match(role: str = "backend", level: str = "junior", skills: list[str] | None = None) -> PostingMatch:
    resp = TestClient(app).get(
        "/api/v1/posting-check", params={"role": role, "level": level, "skills": csv(skills or POSTING_SKILLS)}
    )
    assert resp.status_code == 200, resp.text
    return PostingCheckData.model_validate(resp.json()["data"]).match


def _warnings(read: PostingReadData, *, level: str | None = None, market: MarketSignInputs | None = None) -> PostingWarnings:
    return build_warnings(
        facts_of_read(read), level=level or read.level or "unknown", match=_match(), level_groups=LEVEL_GROUPS, market=market
    )


def _checklist(w: PostingWarnings) -> dict[str, bool | None]:
    return {item.code: item.present for item in w.checklist}


def _sign(w: PostingWarnings, code: str) -> Any:
    return next(s for s in w.signs if s.code == code)


def _pct(value: float | None, cell: str = "vn.backend") -> Stat:
    return Stat.model_validate(
        {"value": value, "kind": "percentile", "display": "shown" if value is not None else "null_data", "cell_id": cell}
    )


def find_banned(text: str) -> list[str]:
    folded = text.casefold()
    return [b for b in BANNED if b in folded]


# ------------------------------------------------------------------------------------------------ AC1 (#244)


def test_fr31_gh244_ac1_bon_muc_deu_co_trang_thai_tin_day_du() -> None:
    w = _warnings(_read(BACKEND_TEXT))
    assert w.status == "ready"
    assert [c.code for c in w.checklist] == list(CHECKLIST_CODES)
    assert _checklist(w) == {
        "company_named": True,
        "salary_stated": True,
        "duties_described": True,
        "title_matches_level": True,
    }


def test_fr31_gh244_ac1_tin_thieu_chi_tiet_danh_dau_khong_co() -> None:
    w = _warnings(_read(FEE_TEXT))
    assert _checklist(w) == {
        "company_named": False,
        "salary_stated": False,
        "duties_described": False,
        "title_matches_level": None,  # chức danh không nêu cấp: chưa so được, khác "không"
    }


@pytest.mark.parametrize(
    ("title_level", "level", "expected"),
    [
        ("junior", "junior", True),
        ("senior", "junior", False),
        ("junior", "entry", True),  # nhóm cấp bậc của config/rules.toml
        ("senior", "entry", False),
        (None, "junior", None),
        ("junior", "unknown", None),
        ("junior", "all", None),
    ],
)
def test_fr31_gh244_ac1_chuc_danh_khop_cap_bac_may_chu_so(title_level: str | None, level: str, expected: bool | None) -> None:
    facts = PostingFacts(company_named=True, duties_described=True, title_level=title_level)
    w = build_warnings(facts, level=level, match=_match(), level_groups=LEVEL_GROUPS)
    assert _checklist(w)["title_matches_level"] is expected


def test_fr31_gh244_luong_chi_ghi_thoa_thuan_la_khong_co_luong_so_va_co_dong_trung_tinh() -> None:
    w = _warnings(_read(CLOUD_TEXT))  # salary_non_numeric = true
    assert _checklist(w)["salary_stated"] is False
    assert w.salary_note == "salary_not_stated"
    assert _sign(w, "d3_high_req_low_pay").reason == "no_numeric_salary"
    assert _warnings(_read(BACKEND_TEXT)).salary_note is None


def test_fr31_gh244_thieu_su_kien_buoc_mot_thi_not_ready_khong_doan() -> None:
    w = build_warnings(PostingFacts(), level="junior", match=_match(), level_groups=LEVEL_GROUPS)
    assert w.status == "not_ready"
    assert w.checklist == [] and w.signs == []


# ------------------------------------------------------------------------------------------------ AC2 (#245)


def test_fr31_gh245_ac2_phi_va_kenh_chat_ca_nhan_kich_hoat_va_tro_toi_trich_dan() -> None:
    read = _read(FEE_TEXT)
    w = _warnings(read)
    d5, d6, d7 = _sign(w, "d5_unusual_contact"), _sign(w, "d6_fee_first"), _sign(w, "d7_no_company")
    assert d5.status == "triggered" and d5.source_field == "contacts"
    assert list(d5.fact.channels) == ["zalo", "telegram"]
    assert {q.channel for q in read.contact_quotes} <= set(d5.fact.channels)  # màn có trích dẫn để hiện
    assert d6.status == "triggered" and d6.source_field == "fee_mentions"
    assert d6.fact.quote_count == len(read.fee_mentions) == 1
    assert d7.status == "triggered" and d7.action == "look_up_company"


def test_fr31_gh245_ac2_co_kenh_cong_ty_thi_d5_khong_kich_hoat_khong_phi_thi_d6_khong() -> None:
    w = _warnings(_read(BACKEND_TEXT))
    assert _sign(w, "d5_unusual_contact").status == "not_triggered"
    assert _sign(w, "d6_fee_first").status == "not_triggered"
    assert _sign(w, "d7_no_company").status == "not_triggered"
    mixed = PostingFacts(company_named=True, duties_described=True, contacts=("zalo", "company_email"))  # type: ignore[arg-type]
    assert _sign(build_warnings(mixed, level="junior", match=_match(), level_groups=LEVEL_GROUPS), "d5_unusual_contact").status == "not_triggered"
    none = PostingFacts(company_named=True, duties_described=True, contacts=())
    assert _sign(build_warnings(none, level="junior", match=_match(), level_groups=LEVEL_GROUPS), "d5_unusual_contact").status == "not_triggered"


def test_fr31_gh245_ac2_so_trich_dan_phi_toi_da_nam() -> None:
    facts = PostingFacts(company_named=True, duties_described=True, fees=5)
    assert _sign(build_warnings(facts, level="junior", match=_match(), level_groups=LEVEL_GROUPS), "d6_fee_first").fact.quote_count == 5


# ------------------------------------------------------------------------------------------------ AC3, AC4 (#246)


def test_fr32_gh246_ac3_tin_khop_co_vong_doi_va_d4_kich_hoat() -> None:
    read = _read(CLOUD_TEXT)
    assert read.collected is not None
    w = _warnings(read)
    assert w.collected_match is not None
    assert (w.collected_match.repost_count, w.collected_match.snapshots_seen) == (read.collected.repost_count, read.collected.snapshots_seen)
    d4 = _sign(w, "d4_reposted")
    assert d4.status == "triggered" and d4.action == "check_original_posting"
    assert (d4.fact.reposts, d4.fact.snapshots_seen) == (3, 41)


@pytest.mark.parametrize(
    ("reposts", "snapshots", "status"),
    [(1, 29, "not_triggered"), (2, 1, "triggered"), (0, 30, "triggered"), (0, 1, "not_triggered")],
)
def test_fr32_gh246_ac3_nguong_d4(reposts: int, snapshots: int, status: str) -> None:
    facts = PostingFacts(company_named=True, duties_described=True, collected_reposts=reposts, collected_snapshots=snapshots)
    w = build_warnings(facts, level="junior", match=_match(), level_groups=LEVEL_GROUPS)
    assert _sign(w, "d4_reposted").status == status
    assert w.collected_match is not None and w.collected_match.repost_count == reposts


def test_fr32_gh246_ac4_khong_khop_thi_d4_khong_danh_gia_duoc_khong_phai_dau_hieu() -> None:
    w = _warnings(_read(BACKEND_TEXT))
    d4 = _sign(w, "d4_reposted")
    assert w.collected_match is None
    assert (d4.status, d4.reason, d4.fact, d4.action) == ("not_evaluable", "not_in_data", None, None)


# ------------------------------------------------------------------------------------------------ D1, D2, D3


def test_fr31_d1_d3_khong_co_so_cua_o_thi_khong_danh_gia_duoc() -> None:
    w = _warnings(_read(BACKEND_TEXT))
    assert (_sign(w, "d1_wide_skills").status, _sign(w, "d1_wide_skills").reason) == ("not_evaluable", "not_enough_data")
    assert (_sign(w, "d3_high_req_low_pay").status, _sign(w, "d3_high_req_low_pay").reason) == ("not_evaluable", "not_enough_data")


def test_fr31_d1_d3_kich_hoat_khi_co_so_cua_o() -> None:
    read = _read(BACKEND_TEXT)
    n = len(_match().skills)
    market = MarketSignInputs(
        p90_skill_count=_pct(float(n)), p75_skill_count=_pct(float(n - 1)), p25_salary=_pct(20_000_000.0), salary_ceiling_vnd_month=18_000_000, salary_compared_vnd_month=18_000_000
    )
    w = _warnings(read, market=market)
    d1, d3 = _sign(w, "d1_wide_skills"), _sign(w, "d3_high_req_low_pay")
    assert d1.status == "triggered" and d1.fact.skill_count == n
    assert d3.status == "triggered" and d3.fact.salary_ceiling_vnd_month == 18_000_000
    calm = MarketSignInputs(
        p90_skill_count=_pct(float(n + 1)), p75_skill_count=_pct(float(n + 1)), p25_salary=_pct(10_000_000.0), salary_ceiling_vnd_month=18_000_000, salary_compared_vnd_month=18_000_000
    )
    w2 = _warnings(read, market=calm)
    assert _sign(w2, "d1_wide_skills").status == "not_triggered"
    assert _sign(w2, "d3_high_req_low_pay").status == "not_triggered"
    hidden = MarketSignInputs(p90_skill_count=_pct(None), p75_skill_count=_pct(None), p25_salary=_pct(None), salary_ceiling_vnd_month=18_000_000, salary_compared_vnd_month=18_000_000)
    assert _sign(_warnings(read, market=hidden), "d1_wide_skills").status == "not_evaluable"


@pytest.mark.parametrize(
    ("groups", "status"),
    [
        (["specific", "specific", "specific", "core"], "triggered"),
        (["specific", "specific", "core", "common"], "not_triggered"),  # đúng 50% không đủ
        (["specific", "specific", "specific"], "not_triggered"),  # dưới 4 kỹ năng
        (["specific", None, "specific", "specific"], "not_evaluable"),
    ],
)
def test_fr31_d2_nguong_ky_nang_rieng(groups: list[str | None], status: str) -> None:
    sign = sign_d2(groups, DEFAULT_THRESHOLDS)
    assert sign.status == status
    if status == "triggered":
        assert (sign.fact.recognised_count, sign.fact.specific_count) == (4, 3)


# ------------------------------------------------------------------------------------------------ AC5, AC6 (#247)


@pytest.mark.parametrize("text", [BACKEND_TEXT, FEE_TEXT, CLOUD_TEXT])
def test_fr31_gh247_ac6_dan_hai_lan_cung_mot_ket_qua(text: str) -> None:
    first = _warnings(_read(text)).model_dump_json()
    second = _warnings(_read(text)).model_dump_json()
    assert first == second


@pytest.mark.parametrize("text", [BACKEND_TEXT, FEE_TEXT, CLOUD_TEXT])
def test_fr31_gh247_ac5_ket_qua_hop_le_va_khong_co_cum_cam(text: str) -> None:
    w = _warnings(_read(text))
    PostingWarnings.model_validate(w.model_dump())  # đúng hình đã chốt ở #230
    assert [s.code for s in w.signs] == list(SIGN_CODES)
    assert w.disclaimer == "signs_are_hints"
    assert find_banned(w.model_dump_json()) == []


def test_fr31_gh247_ac5_bo_quet_bat_duoc_cum_cam() -> None:
    assert find_banned("Đây là tin LỪA ĐẢO") == ["lừa đảo"]
    assert find_banned("có thể là tin giả hoặc tin ma") == ["tin giả", "tin ma"]


def test_ad11_ad22_ham_thuan_khong_nhan_chu_cua_tin() -> None:
    import inspect

    import haido_api.posting_warnings as mod

    source = inspect.getsource(mod)
    assert find_banned(source) == []
    for banned_import in ("sqlalchemy", "logging", "open("):
        assert banned_import not in source
    facts = facts_of_read(_read(FEE_TEXT))
    assert facts.fees == 1 and facts.contacts == ("zalo", "telegram")  # chỉ số và mã, không có trích dẫn


def test_fr31_facts_of_read_khop_query_cua_web() -> None:
    read = _read(CLOUD_TEXT)
    facts = facts_of_read(read)
    assert facts.collected_reposts == 3 and facts.collected_snapshots == 41
    assert facts.salary is None and facts.salary_non_numeric is True
    backend = facts_of_read(_read(BACKEND_TEXT))
    assert isinstance(backend.salary, PostingSalary) and backend.title_level == "junior"
