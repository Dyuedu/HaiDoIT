"""#355: xóa định danh cá nhân khỏi văn bản CV trước khi gửi ra ngoài máy chủ."""

import logging

import pytest

from haido_core.extract.advisor import (
    AdvisorInput,
    AdvisorLlmConfig,
    MarketSkillContext,
    generate_advisor_roadmap,
)
from haido_core.extract.redact import redact_cv_text
from haido_core.vocab.skills import load_seed_skills

CV_VI = """NGUYỄN VĂN AN
Backend Developer
Email: an.nguyen.dev@gmail.com | SĐT: 0912 345 678 | Zalo: +84 987.654.321
Điện thoại bàn: (028) 3822 1234
LinkedIn: linkedin.com/in/nguyen-van-an  GitHub: https://github.com/annguyen
Họ và tên: Nguyễn Văn An
Ngày sinh: 15/03/2001
Địa chỉ: 12 Lê Lợi, Phường Bến Nghé, Quận 1, TP. Hồ Chí Minh
CCCD: 079201001234

KINH NGHIỆM
06/2021 - 03/2023  Công ty ABC — Java, Spring Boot, PostgreSQL, Docker
3 năm kinh nghiệm làm REST API với Python 3.12. Học tại trường 2019 - 2023.
Người tham chiếu: Nguyễn Văn An tự viết mục này.
"""

CV_EN = """John Michael Smith
Full name: John Michael Smith
Date of birth: 1999-07-04
Address: 221B Baker Street, London
Phone: +1 (415) 555-0132
Email: john.smith+cv@example.co.uk
Portfolio: www.johnsmith.dev
Skills: Go, Kubernetes, Redis, AWS. 2 years of experience (01/2022 - present).
"""

PII_VI = [
    "an.nguyen.dev@gmail.com",
    "0912 345 678",
    "987.654.321",
    "3822 1234",
    "linkedin.com/in/nguyen-van-an",
    "github.com/annguyen",
    "Nguyễn Văn An",
    "NGUYỄN VĂN AN",
    "15/03/2001",
    "12 Lê Lợi",
    "Bến Nghé",
    "079201001234",
]
PII_EN = [
    "John Michael Smith",
    "1999-07-04",
    "Baker Street",
    "555-0132",
    "john.smith+cv@example.co.uk",
    "johnsmith.dev",
]
KEEP_VI = [
    "Java",
    "Spring Boot",
    "PostgreSQL",
    "Docker",
    "06/2021 - 03/2023",
    "3 năm kinh nghiệm",
    "Python 3.12",
    "2019 - 2023",
    "Backend Developer",
]
KEEP_EN = ["Go, Kubernetes, Redis, AWS", "2 years of experience", "01/2022 - present"]


@pytest.mark.parametrize("value", PII_VI)
def test_cv_tieng_viet_khong_con_dinh_danh(value: str) -> None:
    assert value not in redact_cv_text(CV_VI).text


@pytest.mark.parametrize("value", PII_EN)
def test_cv_tieng_anh_khong_con_dinh_danh(value: str) -> None:
    assert value not in redact_cv_text(CV_EN).text


def test_giu_ky_nang_thoi_gian_va_cong_nghe() -> None:
    vi = redact_cv_text(CV_VI).text
    en = redact_cv_text(CV_EN).text
    for kept in KEEP_VI:
        assert kept in vi, kept
    for kept in KEEP_EN:
        assert kept in en, kept


def test_thay_bang_nhan_va_dem_theo_loai_khong_tra_gia_tri() -> None:
    res = redact_cv_text(CV_VI)
    for tag in (
        "[EMAIL]",
        "[SĐT]",
        "[LINK]",
        "[HỌ TÊN]",
        "[NGÀY SINH]",
        "[ĐỊA CHỈ]",
        "[SỐ GIẤY TỜ]",
    ):
        assert tag in res.text, tag
    assert res.counts["email"] == 1
    assert res.counts["phone"] >= 3
    assert all(isinstance(v, int) for v in res.counts.values())
    assert "an.nguyen.dev@gmail.com" not in repr(res.counts)


def _inp(doc: str) -> AdvisorInput:
    return AdvisorInput(
        document_chars=doc,
        role="backend",
        role_label="Backend",
        level="junior",
        level_label="Junior",
        market_skills=(
            MarketSkillContext(
                code="java", name_en="Java", name_vi="Java", rate=0.6, group="core"
            ),
        ),
        vocab=load_seed_skills(),
        known_have=(),
    )


def test_van_ban_gui_toi_cong_extract_da_duoc_xoa_dinh_danh(
    caplog: pytest.LogCaptureFixture,
) -> None:
    seen: list[str] = []

    def caller(system_prompt: str, user_prompt: str) -> str:
        seen.append(system_prompt + user_prompt)
        return "không phải JSON"

    cfg = AdvisorLlmConfig(
        mode="auto",
        api_key="k",
        model="claude-haiku-5-5",
        prompt_version="p",
        config_version="c",
    )
    with caplog.at_level(logging.DEBUG):
        plan = generate_advisor_roadmap(_inp(CV_VI), config=cfg, llm_caller=caller)
    assert len(seen) == 1
    for value in PII_VI:
        assert value not in seen[0], value
        assert value not in caplog.text, value
    assert "Spring Boot" in seen[0]
    # Kỹ năng vẫn trích được từ bản gốc khi rơi về bộ dựng thị trường.
    assert "java" in plan.cv_skills
