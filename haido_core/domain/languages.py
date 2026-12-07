"""Ngoại ngữ của một tin: bắt buộc, điểm cộng hay không nhắc (#176, US-A6 #115).

Hàm thuần theo luật: cùng văn bản và cùng `LanguageRules` thì cùng kết quả, không gọi mô hình, không giữ trạng thái giữa hai
lần gọi. Văn bản JD chỉ đi qua hàm này trong bộ nhớ lúc `ingest`; kết quả là ba nhãn, không có chữ nào của tin (AD-11).

Quy tắc đọc (luật nằm ở `config/classify.toml`, mục `[languages]`, không viết trong nhánh if):

- Một lượt nhắc phải có chữ chỉ ngôn ngữ: "tiếng Anh", "English", "TOEIC", "IELTS", "tiếng Nhật", "JLPT", "N1" đến "N5" (chỉ khi
  câu có chữ chỉ chứng chỉ hay cấp). "Nhật", "Japan", "công ty Nhật", "khách hàng Nhật Bản", "đi Nhật onsite" không bao giờ tính:
  chữ "Japanese" hay "English" trần đứng trước một danh từ bối cảnh ("Japanese clients") cũng không tính.
- Câu có cụm phủ định ("không yêu cầu tiếng Nhật") thì lượt nhắc trong mệnh đề đó bị bỏ.
- Lượt nhắc là điểm cộng khi mệnh đề của nó có chữ điểm cộng ("là lợi thế", "ưu tiên", "nice to have"), khi một mệnh đề trước trong
  cùng câu mở đầu bằng chữ điểm cộng ("Ưu tiên có tiếng Anh, tiếng Nhật"), hoặc khi tiêu đề mục gần nhất phía trên có chữ điểm cộng.
  Tiêu đề mục là dòng ngắn không phải gạch đầu dòng, kết thúc bằng dấu hai chấm hoặc có từ khóa tiêu đề.
- Một lượt nhắc bắt buộc ở bất kỳ đâu thì ngôn ngữ đó là `required`, thắng mọi lượt điểm cộng.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass

from haido_core.domain.posting_text import fold

REQUIRED = "required"
PLUS = "plus"
ABSENT = "absent"

LANGUAGES = ("english", "japanese")
"""Hai ngôn ngữ của US-A6, theo thứ tự hiển thị. Khớp mã kỹ năng `english` và `japanese` của từ vựng."""

_NEVER = re.compile(r"(?!x)x")
_BOUNDARY_BEFORE = r"(?<![^\W_])"
_SENTENCE_END = re.compile(r"(?<=[.!?…])\s+|(?<=[a-z0-9)])[.!?…](?=[a-z])")
"""Hết câu: dấu câu rồi khoảng trắng, hoặc dấu câu dính liền chữ kế ("is a plus.proficiency": JD của sàn hay dán các dòng lại)."""
_BUT = "§"
"""Dấu thay chỗ "nhưng", "but", "however" trước khi bỏ dấu: "nhưng" bỏ dấu thành "nhung", trùng với "những" (số nhiều), nên chỗ
này phải thay khi còn dấu."""
_CLAUSE_END = re.compile(r"[,;]\s|;|" + _BUT)
_BUT_JOIN = re.compile(r"\s*[,;]?\s*" + _BUT + r"\s*")
_KEY_THEN_COLON = re.compile(r"(?:\s+[^\s:]+){0,3}\s*:")
"""Sau từ khóa tiêu đề, tối đa ba chữ rồi dấu hai chấm: "Ngoại ngữ: tiếng Anh giao tiếp", "Nice to have: English"."""
_PAREN = re.compile(r"\(([^()]*)\)")
_SCORE = re.compile(r"\d{3,4}|\d\.\d")
"""Điểm của chứng chỉ (800, 7.0): cạnh chữ điểm cộng trong ngoặc thì đó là mức mong muốn, không phải điểm cộng của cả ngôn ngữ."""
_BULLET = re.compile(r"^\s*(?:[-*•+–·▪●○◦>]|\d{1,2}[.)])\s*")


@dataclass(frozen=True, slots=True)
class LanguageRules:
    """Luật đọc ngoại ngữ, đã biên dịch từ `config/classify.toml`. Cụm so khớp trên chữ đã bỏ dấu, chữ thường."""

    terms: tuple[tuple[str, re.Pattern[str]], ...] = ()
    """Mã ngôn ngữ → mẫu các chữ chỉ ngôn ngữ."""
    bare_terms: frozenset[str] = frozenset()
    """Chữ trần ("english", "japanese") có thể là tính từ quốc tịch: bị bỏ khi đứng trước `context_nouns`."""
    cued_terms: frozenset[str] = frozenset()
    """Chữ trần phải có thêm một chữ chỉ kỹ năng ngôn ngữ (`language_cues`) hoặc chữ điểm cộng trong cùng câu mới tính:
    "evolve Japanese omotenashi" không phải yêu cầu, "Good command of Japanese" thì phải."""
    language_cues: re.Pattern[str] = _NEVER
    context_nouns: re.Pattern[str] = _NEVER
    """Danh từ bối cảnh thị trường ("company", "clients", "market"): "Japanese clients" không phải yêu cầu ngôn ngữ."""
    level_terms: tuple[tuple[str, re.Pattern[str]], ...] = ()
    """Cấp chứng chỉ ("n1" đến "n5") của ngôn ngữ: chỉ tính khi câu có `level_context`."""
    level_context: re.Pattern[str] = _NEVER
    plus_markers: re.Pattern[str] = _NEVER
    required_markers: re.Pattern[str] = _NEVER
    """Chữ bắt buộc ("yêu cầu", "must"): mệnh đề có chữ này không nhận điểm cộng lan từ mệnh đề trước."""
    clause_breaks: re.Pattern[str] = _NEVER
    """"nhưng", "but", "however": chữ còn dấu (chưa bỏ dấu), tách mệnh đề; phủ định chỉ bỏ lượt nhắc trong mệnh đề của nó."""
    negations: re.Pattern[str] = _NEVER
    heading_keys: re.Pattern[str] = _NEVER
    max_heading_chars: int = 70
    max_heading_words: int = 4

    @property
    def codes(self) -> tuple[str, ...]:
        return tuple(code for code, _ in self.terms)


def _phrase_regex(phrase: str) -> str:
    """Cụm thành mẫu; chữ "..." là tối đa ba chữ bất kỳ ("no ... required" khớp "no certificate required")."""
    out = ""
    for i, w in enumerate(phrase.split()):
        if w == "...":
            out += r"\s+(?:[^\s,;]+\s+){0,3}"
        else:
            out += (r"\s+" if i and not out.endswith("){0,3}") else "") + re.escape(w)
    return out


def word_pattern(phrases: Sequence[str]) -> re.Pattern[str]:
    """Mẫu tìm bất kỳ cụm nào, hai đầu không được là chữ hoặc số. Danh sách rỗng thì không bao giờ khớp."""
    parts = [_phrase_regex(p) for p in sorted(set(phrases), key=lambda p: (-len(p), p)) if p.strip()]
    return re.compile(_BOUNDARY_BEFORE + "(?:" + "|".join(parts) + r")(?![^\W_])") if parts else _NEVER


def start_pattern(phrases: Sequence[str]) -> re.Pattern[str]:
    """Mẫu cụm đứng ở đầu dòng (sau dấu câu, số): dùng cho từ khóa tiêu đề mục."""
    inner = word_pattern(phrases).pattern
    return re.compile(r"^[\W\d_]*" + inner[len(_BOUNDARY_BEFORE) :]) if phrases else _NEVER


def _has_language(line: str, rules: LanguageRules) -> bool:
    return any(pattern.search(line) for _, pattern in rules.terms)


def _heading_plus(line: str, rules: LanguageRules) -> bool | None:
    """`None` nếu dòng không phải tiêu đề mục; ngược lại True khi tiêu đề có chữ điểm cộng, False khi không (đặt lại).

    Tiêu đề là dòng không phải gạch đầu dòng, ngắn, và là một trong: kết thúc bằng dấu hai chấm; mở đầu bằng từ khóa rồi vài chữ
    và dấu hai chấm ("Ngoại ngữ: ..."); hoặc dòng tựa vài chữ không nhắc ngôn ngữ ("About the role", "Điểm cộng"). Dòng mở
    đầu bằng chữ điểm cộng mà nêu tên ngôn ngữ ("Ưu tiên tiếng Nhật") là một câu, không phải tiêu đề."""
    if len(line) > rules.max_heading_chars or _BULLET.match(line):
        return None
    if line.endswith(":"):
        return rules.plus_markers.search(line) is not None
    key = rules.heading_keys.match(line)
    if key is not None:
        head = _KEY_THEN_COLON.match(line, key.end())
        if head is not None:
            return rules.plus_markers.search(line[: head.end()]) is not None
    if len(line.split()) <= rules.max_heading_words and not line.endswith((".", ",", ";")) and not _has_language(line, rules):
        return rules.plus_markers.search(line) is not None
    return None


def _mute_level_plus(sentence: str, rules: LanguageRules) -> str:
    """Bỏ chữ điểm cộng nằm trong ngoặc cạnh cấp chứng chỉ ("Tiếng Nhật N2 (ưu tiên N1)", "TOEIC 600 (ưu tiên 800)"):
    đó là mức cao hơn mong muốn, bản thân ngôn ngữ vẫn là yêu cầu."""

    def mute(m: re.Match[str]) -> str:
        inner = m.group(1)
        has_level = _SCORE.search(inner) or any(p.search(inner) for _, p in rules.level_terms)
        if not has_level or not rules.plus_markers.search(inner):
            return m.group()
        return "(" + rules.plus_markers.sub(lambda x: " " * len(x.group()), inner) + ")"

    return _PAREN.sub(mute, sentence)


def _mentions(clause: str, sentence: str, rules: LanguageRules) -> list[tuple[int, str]]:
    """`(vị trí, mã ngôn ngữ)` của các lượt nhắc ngôn ngữ trong mệnh đề, đã loại bối cảnh thị trường."""
    found: list[tuple[int, str]] = []
    for code, pattern in rules.terms:
        for m in pattern.finditer(clause):
            if m.group() in rules.bare_terms and rules.context_nouns.match(clause[m.end() :].lstrip()):
                continue  # "Japanese clients": quốc tịch, không phải ngôn ngữ
            if m.group() in rules.cued_terms and not (rules.language_cues.search(sentence) or rules.plus_markers.search(sentence)):
                continue  # "Japanese omotenashi": không có chữ nào nói tới kỹ năng ngôn ngữ
            found.append((m.start(), code))
    if rules.level_terms and rules.level_context.search(sentence):
        for code, pattern in rules.level_terms:
            found.extend((m.start(), code) for m in pattern.finditer(clause))
    return found


def _clauses(sentence: str) -> list[tuple[str, str]]:
    """`(mệnh đề, dấu kết thúc)`; dấu kết thúc là ",", ";", "§" (chỗ "nhưng/but/however") hoặc "" ở mệnh đề cuối."""
    sentence = _BUT_JOIN.sub(_BUT, sentence)
    out: list[tuple[str, str]] = []
    start = 0
    for m in _CLAUSE_END.finditer(sentence):
        out.append((sentence[start : m.start()], m.group().strip()))
        start = m.end()
    out.append((sentence[start:], ""))
    return out


def classify_languages(text: str | None, rules: LanguageRules) -> dict[str, str]:
    """Nhãn của từng ngôn ngữ trong `rules.codes` cho một văn bản JD: `required`, `plus` hoặc `absent`."""
    result = dict.fromkeys(rules.codes, ABSENT)
    heading_plus = False
    prepared = rules.clause_breaks.sub(" " + _BUT + " ", unicodedata.normalize("NFC", (text or "").casefold()))
    for line in fold(prepared).split("\n"):
        heading = _heading_plus(line, rules)
        if heading is not None:
            heading_plus = heading
        for sentence in _SENTENCE_END.split(line):
            sentence = _mute_level_plus(sentence, rules)
            carry = False  # một mệnh đề trước mở đầu bằng chữ điểm cộng thì các mệnh đề sau cùng câu cũng là điểm cộng
            softened: list[str] = []  # lượt nhắc bị phủ định ngay trước "nhưng/but": "Tiếng Anh không cần giỏi, nhưng cần đọc tài liệu"
            for clause, end in _clauses(sentence):
                if rules.required_markers.search(clause):
                    carry = False
                marker = rules.plus_markers.search(clause)
                mentions = _mentions(clause, sentence, rules)
                negated = rules.negations.search(clause) is not None
                dropped: list[str] = []
                if mentions and negated:
                    dropped = [code for _, code in mentions]
                    mentions = []
                elif not mentions and not negated and softened:
                    mentions = [(0, code) for code in softened]  # mệnh đề "nhưng" không nhắc ngôn ngữ nào: nó nói tiếp về lượt nhắc trước
                softened = dropped if end == _BUT else []
                is_plus = marker is not None or carry or heading_plus
                for _, code in mentions:
                    if is_plus:
                        result[code] = PLUS if result[code] == ABSENT else result[code]
                    else:
                        result[code] = REQUIRED
                if end in (";", _BUT):
                    carry = False
                elif marker is not None and (not mentions or marker.start() < min(pos for pos, _ in mentions)):
                    carry = True
    return result
