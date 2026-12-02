"""Xóa định danh cá nhân khỏi văn bản CV trước khi gửi ra ngoài máy chủ (#355).

Chạy hoàn toàn trên RAM. Chỉ trả văn bản đã thay và số lượng theo loại; không giữ giá trị bị xóa.
Cách làm theo nhóm nhận diện bằng mẫu của microsoft/presidio (email, URL, số điện thoại, nhãn ngữ cảnh),
viết lại gọn cho CV tiếng Việt và tiếng Anh, không thêm thư viện.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field

TAG_NAME = "[HỌ TÊN]"
TAG_DOB = "[NGÀY SINH]"
TAG_ADDRESS = "[ĐỊA CHỈ]"
TAG_ID = "[SỐ GIẤY TỜ]"
TAG_EMAIL = "[EMAIL]"
TAG_LINK = "[LINK]"
TAG_PHONE = "[SĐT]"
TAG_DATE = "[NGÀY]"

_SEP = r"\s*[:：]"
# Nhãn đứng đầu dòng; giá trị là phần còn lại của dòng.
_LABELS: tuple[tuple[str, str, re.Pattern[str]], ...] = (
    (
        "name",
        TAG_NAME,
        re.compile(
            r"^(\s*(?:họ\s*(?:và\s*)?tên|tên|full\s*name|name)" + _SEP + r")[^\n]*$",
            re.IGNORECASE | re.MULTILINE,
        ),
    ),
    (
        "dob",
        TAG_DOB,
        re.compile(
            r"^(\s*(?:ngày\s*(?:tháng\s*năm\s*)?sinh|sinh\s*ngày|date\s*of\s*birth|dob|birthday|birth\s*date)"
            + _SEP
            + r")[^\n]*$",
            re.IGNORECASE | re.MULTILINE,
        ),
    ),
    (
        "address",
        TAG_ADDRESS,
        re.compile(
            r"^(\s*(?:địa\s*chỉ|nơi\s*ở|chỗ\s*ở|quê\s*quán|thường\s*trú|tạm\s*trú|address|home\s*address)"
            + _SEP
            + r")[^\n]*$",
            re.IGNORECASE | re.MULTILINE,
        ),
    ),
    (
        "id",
        TAG_ID,
        re.compile(
            r"^(\s*(?:cccd|cmnd|căn\s*cước(?:\s*công\s*dân)?|chứng\s*minh\s*(?:nhân\s*dân|thư)|hộ\s*chiếu|passport|id\s*(?:no\.?|number))"
            + _SEP
            + r")[^\n]*$",
            re.IGNORECASE | re.MULTILINE,
        ),
    ),
)

_EMAIL = re.compile(r"[\w.+%-]+@[\w-]+(?:\.[\w-]+)+")
_LINK = re.compile(
    r"(?:https?://|www\.)\S+"
    r"|\b(?:linkedin|github|gitlab|bitbucket|facebook|fb|behance|dribbble|twitter|x|instagram|medium|topcv|stackoverflow)\.(?:com|me|io|vn)/\S*",
    re.IGNORECASE,
)
_ID_NUMBER = re.compile(r"(?<![\w.+-])(?:\d{12}|\d{9})(?![\w])")
_PHONE = re.compile(
    r"(?<![\w/])(?:\+\d{1,3}[\s.-]?)?(?:\(\d{2,4}\)[\s.-]?)?\d{2,4}(?:[\s.-]?\d{2,4}){1,4}(?![\w/])"
)
_FULL_DATE = re.compile(
    r"\b(?:\d{1,2}[/.-]\d{1,2}[/.-](?:19|20)\d{2}|(?:19|20)\d{2}-\d{2}-\d{2})\b"
)

# Dòng đầu là tiêu đề nghề hay chữ "CV" thì không coi là họ tên.
_NOT_NAME_WORDS = frozenset(
    [
        "cv",
        "resume",
        "curriculum",
        "vitae",
        "profile",
        "portfolio",
        "developer",
        "engineer",
        "intern",
        "internship",
        "fresher",
        "junior",
        "senior",
        "backend",
        "frontend",
        "fullstack",
        "full-stack",
        "data",
        "devops",
        "tester",
        "qa",
        "manager",
        "designer",
        "analyst",
        "software",
        "web",
        "mobile",
        "lý",
        "lịch",
        "sơ",
        "yếu",
        "hồ",
        "kỹ",
        "sư",
        "lập",
        "trình",
        "viên",
        "thực",
        "tập",
        "sinh",
        "chuyên",
    ]
)
_NAME_TOKEN = re.compile(r"^[^\W\d_][^\W\d_'’.-]*(?:['’.-][^\W\d_]+)*$")


@dataclass(frozen=True)
class RedactionResult:
    text: str
    counts: dict[str, int] = field(default_factory=dict)


def _header_name(text: str) -> str | None:
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        tokens = stripped.split()
        if not 2 <= len(tokens) <= 5 or len(stripped) > 60:
            return None
        if any(not _NAME_TOKEN.match(t) for t in tokens):
            return None
        if any(t.casefold() in _NOT_NAME_WORDS for t in tokens):
            return None
        return stripped
    return None


def _is_phone(match: str) -> bool:
    digits = sum(c.isdigit() for c in match)
    return match[0] in "+(0" and 9 <= digits <= 15


def redact_cv_text(text: str) -> RedactionResult:
    """Thay email, số điện thoại, link, số giấy tờ, ngày đầy đủ, dòng họ tên/ngày sinh/địa chỉ và họ tên ở đầu CV."""
    out = unicodedata.normalize("NFC", text)
    counts: Counter[str] = Counter()
    names: set[str] = set()

    header = _header_name(out)
    if header:
        names.add(header)

    for kind, tag, pattern in _LABELS:

        def _sub(m: re.Match[str], kind: str = kind, tag: str = tag) -> str:
            value = m.group(0)[len(m.group(1)) :].strip()
            if not value:
                return m.group(0)
            if kind == "name" and len(value.split()) >= 2:
                names.add(value)
            counts[kind] += 1
            return f"{m.group(1)} {tag}"

        out = pattern.sub(_sub, out)

    for name in sorted(names, key=len, reverse=True):
        out, n = re.subn(
            r"(?<!\w)" + re.escape(name) + r"(?!\w)", TAG_NAME, out, flags=re.IGNORECASE
        )
        counts["name"] += n

    def _count_sub(
        pattern: re.Pattern[str], tag: str, kind: str, src: str, keep=None
    ) -> str:
        def _sub(m: re.Match[str]) -> str:
            if keep is not None and not keep(m.group(0)):
                return m.group(0)
            counts[kind] += 1
            return tag

        return pattern.sub(_sub, src)

    out = _count_sub(_EMAIL, TAG_EMAIL, "email", out)
    out = _count_sub(_LINK, TAG_LINK, "link", out)
    out = _count_sub(_FULL_DATE, TAG_DATE, "date", out)
    out = _count_sub(_ID_NUMBER, TAG_ID, "id", out)
    out = _count_sub(_PHONE, TAG_PHONE, "phone", out, keep=_is_phone)
    return RedactionResult(text=out, counts=dict(counts))
