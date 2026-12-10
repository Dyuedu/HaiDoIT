"""#340 — "lãnh đạo" đứng riêng không còn là lượt nhắc của `leadership` (VietnamWorks có câu "chuyên gia, lãnh đạo nội bộ",
JD nào cũng có "ban lãnh đạo"). Cụm nói đúng kỹ năng vẫn ra mã. Quyết định đã duyệt: `specs/348-ma-ky-nang-sau-278/`.
"""

import json
from importlib.resources import files
from pathlib import Path

import pytest

from haido_core.domain.mapping import VocabularyMapper
from haido_core.domain.posting_text import find_mentions, fold, skill_counts
from haido_core.vocab.skills import load_seed_skills, load_vocabulary

DECISION = json.loads(
    (Path(__file__).resolve().parents[2] / "specs" / "348-ma-ky-nang-sau-278" / "quyet-dinh-2026-12-10.json").read_text(
        encoding="utf-8"
    )
)


def _counts(text: str) -> dict[str, int]:
    vocab = load_vocabulary()
    return skill_counts(fold(text), vocab, VocabularyMapper(vocab))


@pytest.mark.parametrize(
    "text",
    [
        "Phù hợp cho chuyên gia, lãnh đạo nội bộ",
        "Báo cáo trực tiếp cho Ban lãnh đạo công ty",
        "Trình bày với ban lãnh đạo và ban giám đốc",
        "Đội ngũ lãnh đạo giàu kinh nghiệm",
        "Lãnh đạo công ty luôn lắng nghe",
    ],
)
def test_gh340_ac1_cum_ban_lanh_dao_va_cum_chung_khong_ra_leadership(text: str) -> None:
    assert "leadership" not in _counts(text)


@pytest.mark.parametrize(
    "text",
    [
        "Có kỹ năng lãnh đạo tốt",
        "Khả năng lãnh đạo và làm việc nhóm",
        "Có kinh nghiệm quản lý nhóm 5 người",
        "Tư duy lãnh đạo, vai trò lãnh đạo nhóm",
        "leadership skills",
        "Kinh nghiệm lãnh đạo đội ngũ kỹ thuật",
        "Biết dẫn dắt nhóm",
    ],
)
def test_gh340_ac1_cum_noi_dung_ky_nang_van_ra_leadership(text: str) -> None:
    assert _counts(text).get("leadership", 0) >= 1


def test_gh340_lanh_dao_khong_nam_trong_tu_duoc_quet_nhung_van_tra_the() -> None:
    vocab = load_vocabulary()
    assert "lanh dao" not in vocab.scan_terms
    assert vocab.lookup["lanh dao"] == "leadership"
    assert find_mentions("ban lanh dao", vocab) == ()


def test_gh340_bi_danh_cu_cua_leadership_con_nguyen() -> None:
    by_code = {s.code: s for s in load_seed_skills()}
    lookup = load_vocabulary().lookup
    for term in DECISION["leadership"]["add_aliases"]:
        assert lookup[term] == "leadership", term
    for alias in ("ky nang lanh dao", "kha nang lanh dao", "quan ly doi", "quan ly nhom", "mentoring", "coaching"):
        assert fold(alias) in {fold(a) for a in by_code["leadership"].aliases}


def test_gh340_ac3_doi_tu_vung_thi_phien_ban_doi() -> None:
    doc = json.loads(files("haido_core.vocab").joinpath("skills_seed.json").read_text(encoding="utf-8"))
    assert doc["version"] == load_vocabulary().version
    assert doc["version"] != "seed-2026-11-23"
