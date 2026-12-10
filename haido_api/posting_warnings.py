"""Mục `warnings` của `GET /api/v1/posting-check` (#126; #244, #245, #246; FR-31, FR-32).

Hàm thuần, tất định (#247): cùng sự kiện đóng của bước một, cùng cấp bậc, cùng mục `match` và cùng số của ô cho ra cùng một
`PostingWarnings`. Mọi so sánh nằm ở đây (AD-22): web chỉ đặt câu theo mã và in số.

AD-11: hàm chỉ nhận mã và số (`PostingFacts`), không bao giờ nhận chữ của tin hay trích dẫn. Trích dẫn (`fee_mentions`,
`contact_quotes`) và site, ngày thấy đầu, link của tin khớp ở response bước một; màn lấy chúng theo `source_field` của dấu hiệu.

Hình `ready` đã chốt ở #230 (`haido_api/schemas/posting.py`): đủ bốn mục checklist, đủ bảy dấu hiệu D1–D7 theo thứ tự.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from haido_api.schemas.posting import (
    CHECKLIST_CODES,
    DISCLAIMER,
    MAX_FEE_MENTIONS,
    NO_SALARY_NOTE,
    PERSONAL_CHANNELS,
    SIGN_ACTION,
    SIGN_SOURCE_FIELD,
    FeeFirstFact,
    HighReqLowPayFact,
    NoCompanyFact,
    PostingChecklistItem,
    PostingCollectedCounts,
    PostingFacts,
    PostingMatch,
    PostingReadData,
    PostingWarnings,
    PostingWarningSign,
    RepostedFact,
    SignFact,
    SpecificHeavyFact,
    UnusualContactFact,
    WideSkillsFact,
)
from haido_core.domain.display_policy import DisplayState, MeasureKind
from haido_core.domain.envelope import Stat


@dataclass(frozen=True, slots=True)
class SignThresholds:
    """Ngưỡng của D2 và D4 theo FR-31. AD-10 muốn chúng ở `config/rules.toml`; tới khi chuyển, đây là chỗ duy nhất."""

    d2_min_recognised: int = 4
    """D2: tin có ít nhất bấy nhiêu kỹ năng đã nhận diện."""

    d2_specific_share: float = 0.5
    """D2: tỷ lệ kỹ năng nhóm riêng phải lớn hơn (không bằng) mức này."""

    d4_min_reposts: int = 2
    """D4: số lần đăng lại từ mức này."""

    d4_min_snapshots: int = 30
    """D4: hoặc xuất hiện qua từ bấy nhiêu snapshot."""


DEFAULT_THRESHOLDS = SignThresholds()


@dataclass(frozen=True, slots=True)
class MarketSignInputs:
    """Số của ô cho D1 và D3 mà mục `market` (#125) đã đọc. Thiếu số nào thì dấu hiệu đó `not_evaluable` (`not_enough_data`)."""

    p90_skill_count: Stat | None = None
    """P90 số kỹ năng của ô, `kind = percentile` (D1)."""

    p75_skill_count: Stat | None = None
    """P75 số kỹ năng của ô (D3)."""

    p25_salary: Stat | None = None
    """P25 lương của ô, VND một tháng (D3). `null_data` khi ô chưa đủ tin có lương."""

    salary_ceiling_vnd_month: int | None = None
    """Mức cao nhất tin ghi, đã quy VND một tháng (cùng phép quy của `market.salary.converted`): để hiện, không để so."""

    salary_compared_vnd_month: int | None = None
    """Giá trị so sánh của lương tin (`posting_salary_value`, cùng hàm với `market.salary.compared_vnd_month`): D3 so giá trị này với P25."""


def facts_of_read(read: PostingReadData) -> PostingFacts:
    """Sự kiện đóng của bước một, đúng như web gửi lên query (`postingFactsOf` của `web/lib/posting.ts`). Chỉ mã và số."""
    collected = read.collected
    return PostingFacts(
        branch=read.branch,
        years_min=read.years_min,
        salary=read.salary,
        salary_non_numeric=read.salary_non_numeric,
        company_named=read.company_named,
        contacts=tuple(read.contacts),
        fees=len(read.fee_mentions),
        duties_described=read.duties_described,
        title_level=read.title_level,
        collected_reposts=collected.repost_count if collected else None,
        collected_snapshots=collected.snapshots_seen if collected else None,
    )


# ------------------------------------------------------------------------------------------------ checklist (#244)


def title_matches_level(title_level: str | None, level: str, level_groups: Mapping[str, Sequence[str]]) -> bool | None:
    """Chức danh khớp cấp bậc. `None` (chưa so được) khi chức danh không nêu cấp hoặc cấp đã chọn không phải một cấp cụ thể."""
    if title_level is None:
        return None
    if level in level_groups:
        return title_level in level_groups[level]
    if level in ("unknown", "all"):
        return None
    return title_level == level


def build_checklist(facts: PostingFacts, level: str, level_groups: Mapping[str, Sequence[str]]) -> list[PostingChecklistItem]:
    present = {
        "company_named": facts.company_named,
        "salary_stated": facts.salary is not None,
        "duties_described": facts.duties_described,
        "title_matches_level": title_matches_level(facts.title_level, level, level_groups),
    }
    return [PostingChecklistItem(code=code, present=present[code]) for code in CHECKLIST_CODES]  # type: ignore[arg-type]


# ------------------------------------------------------------------------------------------------ dấu hiệu (#245, #246)


def _triggered(code: str, fact: SignFact) -> PostingWarningSign:
    return PostingWarningSign(
        code=code,  # type: ignore[arg-type]
        status="triggered",
        reason=None,
        fact=fact,
        action=SIGN_ACTION[code],  # type: ignore[arg-type]
        source_field=SIGN_SOURCE_FIELD[code],  # type: ignore[arg-type]
    )


def _quiet(code: str) -> PostingWarningSign:
    return PostingWarningSign(code=code, status="not_triggered", reason=None, fact=None, action=None, source_field=None)  # type: ignore[arg-type]


def _unknown(code: str, reason: str) -> PostingWarningSign:
    return PostingWarningSign(code=code, status="not_evaluable", reason=reason, fact=None, action=None, source_field=None)  # type: ignore[arg-type]


def _shown(stat: Stat | None) -> Stat | None:
    if stat is None or stat.kind is not MeasureKind.PERCENTILE or stat.display is not DisplayState.SHOWN or stat.value is None:
        return None
    return stat


def sign_d1(skill_count: int, market: MarketSignInputs | None) -> PostingWarningSign:
    """D1: số kỹ năng đã nhận diện ≥ P90 của ô."""
    p90 = _shown(market.p90_skill_count if market else None)
    if p90 is None or p90.value is None:
        return _unknown("d1_wide_skills", "not_enough_data")
    if skill_count >= p90.value:
        return _triggered("d1_wide_skills", WideSkillsFact(kind="d1_wide_skills", skill_count=skill_count, p90=p90))
    return _quiet("d1_wide_skills")


def sign_d2(groups: Sequence[str | None], thresholds: SignThresholds = DEFAULT_THRESHOLDS) -> PostingWarningSign:
    """D2: ≥ 4 kỹ năng đã nhận diện và hơn 50% thuộc nhóm riêng. Nhóm `None` (ô chưa đủ mẫu để chia nhóm) thì không đánh giá được."""
    if any(g is None for g in groups):
        return _unknown("d2_specific_heavy", "not_enough_data")
    recognised = len(groups)
    specific = sum(1 for g in groups if g == "specific")
    if recognised >= thresholds.d2_min_recognised and specific > thresholds.d2_specific_share * recognised:
        fact = SpecificHeavyFact(kind="d2_specific_heavy", recognised_count=recognised, specific_count=specific)
        return _triggered("d2_specific_heavy", fact)
    return _quiet("d2_specific_heavy")


def sign_d3(facts: PostingFacts, skill_count: int, market: MarketSignInputs | None) -> PostingWarningSign:
    """D3: tin có lương số, ô đủ tin có lương; số kỹ năng ≥ P75 trong khi giá trị so sánh của lương tin ≤ P25 (DEC-10: trung điểm của
    khoảng, "Từ A" là A, "Tới X" là X x hệ số). Fact ghi cả mức cao nhất tin ghi lẫn giá trị đã so."""
    if facts.salary is None or not (facts.salary.min or facts.salary.max):  # không có lương, hoặc lương 0 (không có số)
        return _unknown("d3_high_req_low_pay", "no_numeric_salary")
    p75 = _shown(market.p75_skill_count if market else None)
    p25 = _shown(market.p25_salary if market else None)
    ceiling = market.salary_ceiling_vnd_month if market else None
    compared = market.salary_compared_vnd_month if market else None
    if p75 is None or p25 is None or p75.value is None or p25.value is None or ceiling is None or compared is None:
        return _unknown("d3_high_req_low_pay", "not_enough_data")
    if skill_count >= p75.value and compared <= p25.value:
        fact = HighReqLowPayFact(
            kind="d3_high_req_low_pay",
            skill_count=skill_count,
            p75_skill_count=p75,
            salary_ceiling_vnd_month=ceiling,
            compared_vnd_month=compared,
            p25_salary=p25,
        )
        return _triggered("d3_high_req_low_pay", fact)
    return _quiet("d3_high_req_low_pay")


def sign_d4(facts: PostingFacts, thresholds: SignThresholds = DEFAULT_THRESHOLDS) -> PostingWarningSign:
    """D4: tin khớp một tin đã thu thập và đăng lại ≥ 2 lần hoặc qua ≥ 30 snapshot. Không khớp: "chưa có trong dữ liệu"."""
    reposts, snapshots = facts.collected_reposts, facts.collected_snapshots
    if reposts is None or snapshots is None:
        return _unknown("d4_reposted", "not_in_data")
    if reposts >= thresholds.d4_min_reposts or snapshots >= thresholds.d4_min_snapshots:
        return _triggered("d4_reposted", RepostedFact(kind="d4_reposted", reposts=reposts, snapshots_seen=snapshots))
    return _quiet("d4_reposted")


def sign_d5(facts: PostingFacts) -> PostingWarningSign:
    """D5: chỉ có kênh Zalo, Telegram hoặc email cá nhân, không có kênh công ty. Tin không có kênh nào thì không kích hoạt."""
    channels = list(dict.fromkeys(facts.contacts))
    if channels and all(c in PERSONAL_CHANNELS for c in channels):
        return _triggered("d5_unusual_contact", UnusualContactFact(kind="d5_unusual_contact", channels=channels))
    return _quiet("d5_unusual_contact")


def sign_d6(facts: PostingFacts) -> PostingWarningSign:
    """D6: tin nhắc phí hoặc đặt cọc (số trích dẫn của bước một, tối đa 5)."""
    if facts.fees:
        return _triggered("d6_fee_first", FeeFirstFact(kind="d6_fee_first", quote_count=min(facts.fees, MAX_FEE_MENTIONS)))
    return _quiet("d6_fee_first")


def sign_d7(facts: PostingFacts) -> PostingWarningSign:
    """D7: tin không nêu tên công ty."""
    if facts.company_named is False:
        return _triggered("d7_no_company", NoCompanyFact(kind="d7_no_company"))
    return _quiet("d7_no_company")


def build_signs(
    facts: PostingFacts,
    match: PostingMatch,
    market: MarketSignInputs | None = None,
    thresholds: SignThresholds = DEFAULT_THRESHOLDS,
) -> list[PostingWarningSign]:
    """Bảy dấu hiệu D1–D7 theo thứ tự. Số kỹ năng là số kỹ năng đã nhận diện của mục `match` (không tính chữ chưa nhận diện)."""
    skill_count = len(match.skills)
    return [
        sign_d1(skill_count, market),
        sign_d2([s.group for s in match.skills], thresholds),
        sign_d3(facts, skill_count, market),
        sign_d4(facts, thresholds),
        sign_d5(facts),
        sign_d6(facts),
        sign_d7(facts),
    ]


NOT_READY = PostingWarnings(status="not_ready", checklist=[], signs=[], collected_match=None, salary_note=None, disclaimer=None)


def build_warnings(
    facts: PostingFacts,
    *,
    level: str,
    match: PostingMatch,
    level_groups: Mapping[str, Sequence[str]],
    market: MarketSignInputs | None = None,
    thresholds: SignThresholds = DEFAULT_THRESHOLDS,
) -> PostingWarnings:
    """Mục `warnings` `ready`; `not_ready` khi query thiếu `company_named` hoặc `duties_described` (không đoán sự kiện thiếu).

    Args:
        facts: sự kiện đóng của bước một (query của `posting-check`).
        level: cấp bậc đã chọn (mã của `labels.level`, tên nhóm của `level_groups` hoặc `all`).
        match: mục `match` đã dựng cho cùng request.
        level_groups: `RulesConfig.level_groups`.
        market: số của ô cho D1, D3; `None` tới khi #125 nối.
    """
    if facts.company_named is None or facts.duties_described is None:
        return NOT_READY
    collected = (
        PostingCollectedCounts(repost_count=facts.collected_reposts, snapshots_seen=facts.collected_snapshots)
        if facts.collected_reposts is not None and facts.collected_snapshots is not None
        else None
    )
    return PostingWarnings(
        status="ready",
        checklist=build_checklist(facts, level, level_groups),
        signs=build_signs(facts, match, market, thresholds),
        collected_match=collected,
        salary_note=NO_SALARY_NOTE if facts.salary is None else None,  # type: ignore[arg-type]
        disclaimer=DISCLAIMER,  # type: ignore[arg-type]
    )
