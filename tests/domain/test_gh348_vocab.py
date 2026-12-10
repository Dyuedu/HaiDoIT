"""#348 — mã kỹ năng cho các thẻ còn sót sau #278: mỗi thẻ từ 20 tin ở snapshot 2026-12-10 có mã hoặc nằm trong danh sách
loại trừ có lý do (AC1), Anh/Việt cùng một mã (AC2), thẻ chung chung chỉ tra thẻ (AC3), từ vựng đổi phiên bản (AC4).

Nguồn: `gaps-2026-12-10.json` (kết quả `tools/vocab/skill_gaps.py` trên prod); quyết định đã duyệt:
`quyet-dinh-2026-12-10.json`. Cả hai nằm trong `specs/348-ma-ky-nang-sau-278/`.
"""

import json
from pathlib import Path

import pytest

from haido_core.domain.mapping import VocabularyMapper
from haido_core.domain.posting_text import find_mentions, fold
from haido_core.domain.registry import Mention
from haido_core.vocab.skills import load_exclusions, load_seed_skills, load_vocabulary

SPEC = Path(__file__).resolve().parents[2] / "specs" / "348-ma-ky-nang-sau-278"
MIN_POSTINGS = 20
NEW_CODES = ("maven", "juniper", "wordpress", "testrail", "notion", "sharepoint", "power_apps", "wireframing")


def _json(name: str) -> dict:
    return json.loads((SPEC / name).read_text(encoding="utf-8"))


GAPS = _json("gaps-2026-12-10.json")
DECISION = _json("quyet-dinh-2026-12-10.json")


def test_gh348_ac1_moi_the_tu_20_tin_co_ma_hoac_nam_trong_danh_sach_loai_tru() -> None:
    vocab = load_vocabulary()
    excluded = {e.key: e for e in load_exclusions().entries}
    unresolved = []
    for skill in GAPS["skills"]:
        key = skill["key"]
        if skill["postings"] < MIN_POSTINGS or key in vocab.lookup or key in vocab.composites:
            continue
        entry = excluded.get(key)
        if entry is None or not entry.reason.strip():
            unresolved.append(key)
    assert unresolved == []


def test_gh348_ac1_262_the_loai_tru_moi_co_ly_do_va_so_tin_bang_chung() -> None:
    exclusions = load_exclusions()
    postings = {s["key"]: s["postings"] for s in GAPS["skills"]}
    decided = [r for r in DECISION["rows"] if r["action"] == "exclude"]
    assert len(decided) == 262
    by_key = {e.key: e for e in exclusions.entries}
    for row in decided:
        entry = by_key[row["key"]]
        assert entry.reason == row["target"]
        assert entry.postings == postings[row["key"]] == row["postings"] >= MIN_POSTINGS
        assert entry.spelling == row["spelling"]
    assert len(exclusions.entries) == 158 + 262
    assert exclusions.snapshot == "2026-12-10"
    assert exclusions.version == "excluded-2026-12-10"
    assert exclusions.keys.isdisjoint(set(load_vocabulary().lookup))


def test_gh348_ac2_moi_dong_quyet_dinh_ra_dung_ma_da_duyet() -> None:
    vocab = load_vocabulary()
    wrong = []
    for row in DECISION["rows"]:
        key, target = row["key"], row["target"]
        if row["action"] in ("alias", "new"):
            if vocab.lookup.get(key) != target:
                wrong.append((key, vocab.lookup.get(key), target))
        else:
            assert key not in vocab.lookup, key
    assert wrong == []
    assert len(DECISION["rows"]) == 326


def test_gh348_ac2_tam_ma_moi_co_ten_anh_viet_nguon_va_moi_cach_viet_ve_mot_ma() -> None:
    by_code = {s.code: s for s in load_seed_skills()}
    lookup = load_vocabulary().lookup
    assert tuple(DECISION["new"]) == NEW_CODES
    assert len(by_code) == 265 + 8
    for code, spec in DECISION["new"].items():
        skill = by_code[code]
        assert skill.name_en == spec["name_en"]
        assert skill.name_vi == spec["name_vi"]
        assert skill.source.startswith("gh-348")
        terms = {fold(spec["name_en"]), fold(spec["name_vi"]), *spec["keys"]}
        assert {lookup[t] for t in terms} == {code}, code


def test_gh348_ac2_hai_ma_khong_giu_chung_mot_khoa_sau_khi_bo_dau() -> None:
    owner: dict[str, str] = {}
    for skill in load_seed_skills():
        for term in (skill.name_en, skill.name_vi, *skill.aliases):
            assert owner.setdefault(fold(term), skill.code) == skill.code, term


def test_gh348_ac2_cach_viet_anh_va_viet_cua_cung_mot_ky_nang_ve_mot_ma() -> None:
    lookup = load_vocabulary().lookup
    assert lookup["wireframing"] == lookup["thiet ke wireframe"] == "wireframing"
    assert lookup["miro"] == lookup["balsamiq"] == lookup["axure"] == "wireframing"
    assert lookup["power apps"] == "power_apps"


def test_gh348_ac3_the_chung_chung_chi_tra_the_khong_quet_trong_jd() -> None:
    vocab = load_vocabulary()
    mapper = VocabularyMapper(vocab)
    assert len(DECISION["scan_skip"]) == 15
    for term in DECISION["scan_skip"]:
        assert term not in vocab.scan_terms, term
        assert term in vocab.lookup, term
    text = "mang luoi, make sure, ad hoc, index, dashboards, scalability, ung dung ai, bao mat du lieu, theo doi tien do"
    assert find_mentions(text, vocab) == ()
    assert mapper.map_mentions([Mention(t, 0, len(t)) for t in ("scalability", "bao mat du lieu")])[0].skill_id is not None


def test_gh348_the_moi_van_duoc_quet_trong_jd() -> None:
    vocab = load_vocabulary()
    mapper = VocabularyMapper(vocab)
    text = "kinh nghiem maven, wordpress, sharepoint, power apps, testrail, notion, juniper, balsamiq"
    ids = [m.skill_id for m in mapper.map_mentions(list(find_mentions(text, vocab)))]
    assert ids == ["maven", "wordpress", "sharepoint", "power_apps", "testrail", "notion", "juniper", "wireframing"]


def test_gh348_ac4_phien_ban_doi_va_ma_cu_con() -> None:
    vocab = load_vocabulary()
    assert vocab.version == "seed-2026-12-10"
    assert load_exclusions().version == "excluded-2026-12-10"
    codes = {s.code for s in load_seed_skills()}
    old = set(json.loads((SPEC.parent / "278-ma-ky-nang-thuong-gap" / "quyet-dinh-2026-11-20.json").read_text("utf-8"))["new"])
    assert old <= codes
    assert len(codes) == 273


@pytest.mark.parametrize("code", NEW_CODES)
def test_gh348_ma_moi_co_trong_tu_vung(code: str) -> None:
    assert code in set(load_vocabulary().lookup.values())



# Vòng review 2026-12-10: năm thẻ chỉ tra thẻ và ba từ ngắn trong ngữ cảnh khác.
REVIEW_TAG_ONLY = ("may in", "nac", "alerting", "authorization", "product design")


def test_gh348_review_nam_the_chi_tra_the_khong_quet_trong_jd() -> None:
    vocab = load_vocabulary()
    for term in REVIEW_TAG_ONLY:
        assert term not in vocab.scan_terms, term
    for sentence in (
        "we may in some cases ask for a reference",
        "alerting on call rotation is handled by another team",
        "authorization of the request is done by the manager",
        "product design is led by the studio",
        "NAC is the name of the committee",
    ):
        assert find_mentions(fold(sentence), vocab) == (), sentence


def test_gh348_review_nam_the_van_tra_ra_ma_khi_la_the_cua_trang() -> None:
    vocab = load_vocabulary()
    mapper = VocabularyMapper(vocab)
    for term in REVIEW_TAG_ONLY:
        assert term in vocab.lookup, term
        assert mapper.map_mentions([Mention(term, 0, len(term))])[0].skill_id == vocab.lookup[term], term
    assert set(REVIEW_TAG_ONLY) <= set(DECISION["scan_skip"])


@pytest.mark.parametrize(
    "sentence",
    ["doc them ad hoc", "mo file index.html", "mang lai gia tri cho khach hang", "mang laptop den van phong"],
)
def test_gh348_review_ad_index_mang_trong_ngu_canh_khac_khong_ra_luot_nhac(sentence: str) -> None:
    mentions = find_mentions(sentence, load_vocabulary())
    assert not {m.text for m in mentions} & {"ad", "index", "mang"}, sentence
