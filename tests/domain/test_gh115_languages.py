"""AD-11, AD-2, gh176 — bộ phân loại ngoại ngữ của một tin (#176, #115).

Hàm thuần `classify_languages(text, rules)` trả `required`, `plus` hoặc `absent` cho tiếng Anh và tiếng Nhật. Bộ câu có
nhãn dưới đây gồm câu tiếng Việt và tiếng Anh; nhãn là cách đọc của người viết test, xem `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`.
"""

import pytest

from haido_core.config import load_classify_config
from haido_core.domain.languages import (
    ABSENT,
    LANGUAGES,
    PLUS,
    REQUIRED,
    classify_languages,
)

RULES = load_classify_config().languages

# (văn bản, tiếng Anh, tiếng Nhật)
LABELLED: list[tuple[str, str, str]] = [
    # bắt buộc
    ("Yêu cầu: Có khả năng giao tiếp tiếng Anh tốt", REQUIRED, ABSENT),
    ("TOEIC 600 trở lên", REQUIRED, ABSENT),
    ("Good English communication skills", REQUIRED, ABSENT),
    ("Anh văn giao tiếp tốt", REQUIRED, ABSENT),
    ("Tiếng Nhật N2 trở lên", ABSENT, REQUIRED),
    ("Có chứng chỉ JLPT N3", ABSENT, REQUIRED),
    ("Japanese N2 required", ABSENT, REQUIRED),
    ("Fluent in English and Japanese (JLPT N2)", REQUIRED, REQUIRED),
    ("Yêu cầu:\n- Tiếng Anh đọc hiểu tài liệu kỹ thuật", REQUIRED, ABSENT),
    # điểm cộng trong chính câu
    ("Tiếng Anh là một lợi thế", PLUS, ABSENT),
    ("Có chứng chỉ IELTS 6.0 là điểm cộng", PLUS, ABSENT),
    ("Ưu tiên ứng viên có tiếng Nhật", ABSENT, PLUS),
    ("Biết tiếng Nhật được ưu tiên", ABSENT, PLUS),
    ("English is a plus", PLUS, ABSENT),
    ("Bonus: fluent English", PLUS, ABSENT),
    ("Preferred: Japanese language skills", ABSENT, PLUS),
    ("Có chứng chỉ JLPT N3 là lợi thế", ABSENT, PLUS),
    # điểm cộng theo tiêu đề mục
    ("Nice to have:\n- IELTS 6.5\n- Tiếng Nhật", PLUS, PLUS),
    ("Yêu cầu:\n- Tiếng Anh đọc hiểu tài liệu\nƯu tiên:\n- Tiếng Nhật N3", REQUIRED, PLUS),
    ("Điểm cộng\n- Có TOEIC 700\nYêu cầu\n- Biết tiếng Nhật", PLUS, REQUIRED),
    # nhiều lượt nhắc: bắt buộc thắng điểm cộng
    ("Tiếng Anh giao tiếp tốt.\nƯu tiên có IELTS 6.5", REQUIRED, ABSENT),
    ("Nice to have: English\nRequired: English reading", REQUIRED, ABSENT),
    # hai ngôn ngữ trong một câu
    ("Tiếng Anh tốt, tiếng Nhật là lợi thế", REQUIRED, PLUS),
    ("Ưu tiên có tiếng Anh, tiếng Nhật", PLUS, PLUS),
    # bối cảnh thị trường hoặc quốc tịch: không phải yêu cầu ngôn ngữ
    ("Làm việc với khách hàng Nhật Bản", ABSENT, ABSENT),
    ("Công ty Nhật, môi trường chuyên nghiệp", ABSENT, ABSENT),
    ("Dự án cho thị trường Nhật", ABSENT, ABSENT),
    ("Cơ hội đi Nhật onsite 6 tháng", ABSENT, ABSENT),
    ("Japanese company with a friendly culture", ABSENT, ABSENT),
    ("You will work with Japanese clients", ABSENT, ABSENT),
    ("Làm việc trực tiếp với team Nhật; tiếng Nhật là điểm cộng", ABSENT, PLUS),
    # phủ định và không nhắc
    ("Không yêu cầu tiếng Nhật", ABSENT, ABSENT),
    ("No Japanese required", ABSENT, ABSENT),
    ("Không yêu cầu kinh nghiệm", ABSENT, ABSENT),
    ("Hiểu biết về mô hình N1 và N2 trong cơ sở dữ liệu", ABSENT, ABSENT),
    ("", ABSENT, ABSENT),
    # đợt "review fixes" 2026-12-07
    # 1. câu mở đầu bằng chữ tiêu đề mà nêu tên ngôn ngữ thì không phải tiêu đề
    ("Ưu tiên tiếng Nhật\nTiếng Anh giao tiếp tốt", REQUIRED, PLUS),
    ("Ưu tiên biết Java\nTiếng Anh tốt", REQUIRED, ABSENT),
    # 2. phủ định tiếng Anh
    ("English is not mandatory", ABSENT, ABSENT),
    ("English is not a must", ABSENT, ABSENT),
    ("English is not required", ABSENT, ABSENT),
    ("English is optional", ABSENT, ABSENT),
    ("English is not essential", ABSENT, ABSENT),
    ("No certificate required for English", ABSENT, ABSENT),
    # 3. tách mệnh đề ở "nhưng", "but", "however"
    ("Không yêu cầu tiếng Nhật nhưng tiếng Anh tốt", REQUIRED, ABSENT),
    ("Tiếng Anh không cần giỏi, nhưng cần đọc tài liệu", REQUIRED, ABSENT),
    ("No Japanese needed but good English", REQUIRED, ABSENT),
    ("Japanese is not required, however English is a must", REQUIRED, ABSENT),
    ("Những ứng viên biết tiếng Nhật", ABSENT, REQUIRED),
    # 4. điểm cộng không lan qua dấu chấm phẩy và dừng ở mệnh đề có chữ bắt buộc
    ("Ưu tiên tiếng Nhật; yêu cầu tiếng Anh", REQUIRED, PLUS),
    ("Ưu tiên tiếng Nhật; tiếng Anh tốt", REQUIRED, PLUS),
    ("Ưu tiên IELTS\nTiếng Nhật N2 trở lên", PLUS, REQUIRED),
    ("Ưu tiên có tiếng Nhật, bắt buộc tiếng Anh", REQUIRED, PLUS),
    # 5. chữ điểm cộng trong ngoặc cạnh cấp chứng chỉ
    ("Tiếng Nhật N2 (ưu tiên N1)", ABSENT, REQUIRED),
    ("Tiếng Anh (ưu tiên)", PLUS, ABSENT),
    ("TOEIC 600 (ưu tiên 800)", REQUIRED, ABSENT),
    ("IELTS 6.0 (preferred 7.0, 7.5)", REQUIRED, ABSENT),
    # 6. mọi dòng tiêu đề đặt lại điểm cộng theo mục
    ("Điểm cộng:\n- Biết Docker\nNgoại ngữ: tiếng Anh giao tiếp", REQUIRED, ABSENT),
    ("Nice to have:\n- Git\nAbout the role\n- Good English required", REQUIRED, ABSENT),
    ("Nice to have:\n- Git\nLanguages:\n- English", REQUIRED, ABSENT),
    ("Ưu tiên:\n- Kinh nghiệm Java\nNgoại ngữ:\n- Tiếng Nhật", ABSENT, REQUIRED),
    # 7. N1 đến N5 cần chữ chỉ tiếng Nhật trong cùng câu
    ("Tiếng Anh tốt, đạt cấp N2 về Docker", REQUIRED, ABSENT),
    ("Đạt level N3 của chương trình", ABSENT, ABSENT),
    ("Tiếng Nhật N2 trở lên, tiếng Anh", REQUIRED, REQUIRED),
]


def test_gh176_bo_cau_co_nhan_co_it_nhat_25_ca_va_du_ba_loai_nhan() -> None:
    assert len(LABELLED) >= 25
    seen = {label for _, en, ja in LABELLED for label in (en, ja)}
    assert seen == {REQUIRED, PLUS, ABSENT}


@pytest.mark.parametrize(("text", "english", "japanese"), LABELLED, ids=[f"{i:02d}" for i in range(len(LABELLED))])
def test_ad11_gh176_phan_loai_ngoai_ngu_theo_bo_cau_co_nhan(text: str, english: str, japanese: str) -> None:
    assert classify_languages(text, RULES) == {"english": english, "japanese": japanese}


def test_gh176_ket_qua_luon_co_du_hai_ngon_ngu_theo_thu_tu_co_dinh() -> None:
    assert LANGUAGES == ("english", "japanese")
    assert list(classify_languages("Python, SQL", RULES)) == ["english", "japanese"]


def test_gh176_cung_dau_vao_cung_ket_qua_va_khong_giu_trang_thai_giua_hai_lan_goi() -> None:
    plus_heading = "Nice to have:\n- English"
    assert classify_languages(plus_heading, RULES)["english"] == PLUS
    assert classify_languages("- English", RULES)["english"] == REQUIRED  # tiêu đề của lần trước không dính sang
    assert classify_languages(plus_heading, RULES) == classify_languages(plus_heading, RULES)


def test_gh176_mot_chu_nhat_hay_japan_tron_khong_bao_gio_tinh() -> None:
    for text in ("Nhật", "Japan", "Nhật Bản", "tại Tokyo, Japan", "N2"):
        assert classify_languages(text, RULES) == {"english": ABSENT, "japanese": ABSENT}, text


def test_gh176_van_ban_dai_phan_loai_nhanh() -> None:
    text = ("- Làm việc nhóm, tinh thần trách nhiệm cao, học hỏi nhanh. " * 400) + "\nƯu tiên:\n- Tiếng Nhật N2"
    assert classify_languages(text, RULES) == {"english": ABSENT, "japanese": PLUS}


def test_gh176_luat_nam_o_classify_toml_co_phien_ban_moi() -> None:
    cfg = load_classify_config()
    assert cfg.version == "classify-2026-12-07.1"
    assert cfg.languages.plus_markers and cfg.languages.context_nouns and cfg.languages.negations


def test_gh176_japanese_tron_can_chu_chi_ky_nang_ngon_ngu_trong_cau() -> None:
    """Ca thật của bộ 50 tin (#176): 'Japanese omotenashi' là chữ về văn hóa, không phải yêu cầu ngôn ngữ."""
    assert classify_languages("Our mission: evolve Japanese omotenashi through technology.", RULES)["japanese"] == ABSENT
    assert classify_languages("Good command of Japanese, both written and spoken.", RULES)["japanese"] == REQUIRED
    assert classify_languages("Japanese is a plus", RULES)["japanese"] == PLUS


def test_gh176_cau_dinh_lien_khong_dung_diem_cong_cua_cau_truoc() -> None:
    """Ca thật: JD dán liền các dòng ('... certification is a plus.proficiency in English ...'); điểm cộng của câu trước không lan sang."""
    glued = "PMP or similar certification is a plus.Proficiency in English is required."
    assert classify_languages(glued, RULES)["english"] == REQUIRED
    assert classify_languages("Tiếng Anh là lợi thế.Biết tiếng Nhật N2", RULES) == {"english": PLUS, "japanese": REQUIRED}
