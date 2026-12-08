"""Mức khớp của tin dán với hồ sơ (FR-28, FR-29, #230). Chỉ ở API (AD-22): web không đếm, không so mã.

`build_match` nhận tỷ lệ kỹ năng của ô đã dùng (`SkillRatesData`, đã quay về nếu cần) cùng mã kỹ năng của tin và của hồ sơ, và
trả mục `match` của `posting-check`. Bản giả và bản thật (#234) dùng chung hàm này, nên số và nhóm không lệch giữa hai nguồn.

Quy ước về nhóm (FR-29, bản giả; bản thật #234 theo cùng quy ước vì dùng chung hàm này, không có khác biệt):

- kỹ năng có dòng trong ô: nhóm của dòng (`company_specific` của θ gọi là `specific`);
- kỹ năng của tin mà ô không có dòng hiện: nhóm `specific` ("hiếm ở ô"), tỷ lệ thật của ô nếu nguồn đưa `raw_rates` (bản thật), không thì 0;
- ô không có dòng nào hiện số (dưới ngưỡng mẫu, kể cả sau khi quay về): `not_enough_data`, không nhóm, tỷ lệ `null_data`.
`build_market` (#125, FR-30, #240–#242) dựng mục `market`: số năm và số kỹ năng của tin thành phân vị (hạng giữa, phép 5) so với
phân bố của cùng ô; lương công bố (đã quy về VND một tháng, AD-10) so với khoảng giữa P25 đến P75 của ô (DEC-10 đề xuất ở #136).
Ngưỡng do `suppression_for` quyết (một chỗ duy nhất so với `min_sample`); khoảng tin cậy 95% chỉ khi `min_sample <= n < ci_below_n`
(AD-26), seed từ snapshot, ô và thước đo (#105). Nguồn chỉ đưa phân bố (giá trị → số tin); không nguồn nào tự so ngưỡng.
"""

import math
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from haido_api.schemas.market import SkillLabel, SkillRatesData
from haido_api.schemas.posting import (
    GROUP_ORDER,
    GroupCode,
    PostingFacts,
    PostingFxRate,
    PostingGroupCount,
    PostingMarket,
    PostingMatch,
    PostingMatchedSkill,
    PostingMatchLevel,
    PostingPercentile,
    PostingSalaryComparison,
    PostingSalaryConversion,
    match_percent,
)
from haido_core.domain.display_policy import DisplayState, MeasureKind, suppression_for
from haido_core.domain.envelope import CellMeta, Stat
from haido_core.domain.percentiles import PercentileCalculator, percentile_rank
from haido_core.domain.registry import PercentileRequest, PercentileResult
from haido_core.vocab.skills import find_seed_skill

__all__ = ["MarketSample", "build_market", "build_match", "match_percent"]

_GROUP_OF_THETA: dict[str, GroupCode] = {"core": "core", "common": "common", "company_specific": "specific"}


def build_match(
    rates: SkillRatesData,
    posting_skills: Sequence[str],
    have: Collection[str],
    weights: Mapping[str, int],
    config_version: str,
    raw_rates: Mapping[str, float] | None = None,
) -> PostingMatch:
    """Mục `match` của `posting-check`.

    Args:
        rates: tỷ lệ kỹ năng của ô đã dùng (kết quả của `skill_rates`, nguồn nào cũng được).
        posting_skills: mã kỹ năng của tin (đã nằm trong bộ từ vựng, route đã kiểm), có thể trùng.
        have: mã kỹ năng của hồ sơ; rỗng là không có hồ sơ.
        weights: trọng số `core`, `common`, `specific` từ `config/rules.toml` (AD-10).
        config_version: phiên bản cấu hình đã cho `weights`.
        raw_rates: tỷ lệ mọi kỹ năng của cùng ô, kể cả kỹ năng dưới θ_common mà `rates.rows` bỏ (bản thật, review #234).
            Kỹ năng của tin không có dòng trong `rates.rows` lấy tỷ lệ ở đây; không có thì 0.
    """
    codes = list(dict.fromkeys(posting_skills))
    profile = set(have)
    profiled = bool(profile)
    by_code = {row.skill: row for row in rates.rows}
    ready = any(row.rate.display is not DisplayState.NULL_DATA for row in rates.rows)

    matched: list[PostingMatchedSkill] = []
    for code in codes:
        seed = find_seed_skill(code)
        if seed is None:
            raise ValueError(f"Kỹ năng {code!r} không có trong bộ từ vựng.")
        row = by_code.get(code)
        if not ready:
            rate = row.rate if row is not None else Stat(
                value=None, kind=MeasureKind.SKILL_RATE, display=DisplayState.NULL_DATA, cell_id=rates.cell_id
            )
            group: GroupCode | None = None
        elif row is None:
            value = (raw_rates or {}).get(code, 0.0)
            rate = Stat(value=value, kind=MeasureKind.SKILL_RATE, display=DisplayState.SHOWN, cell_id=rates.cell_id)
            group = "specific"
        else:
            rate = row.rate
            group = _GROUP_OF_THETA[row.group] if row.group is not None else "specific"
        matched.append(
            PostingMatchedSkill(
                skill=SkillLabel(code=seed.code, name_en=seed.name_en, name_vi=seed.name_vi),
                group=group,
                rate=rate,
                have=(code in profile) if profiled else None,
            )
        )
    rank = {g: i for i, g in enumerate(GROUP_ORDER)}
    matched.sort(key=lambda s: (rank[s.group] if s.group else len(rank), -(s.rate.value or 0.0), s.skill.code))
    cv_first = [s.skill.code for s in matched if s.have]

    if not matched:
        return PostingMatch(status="no_skills", skills=[], groups=[], level=None, cv_first=[], config_version=config_version)
    if not ready:
        return PostingMatch(
            status="not_enough_data", skills=matched, groups=[], level=None, cv_first=cv_first, config_version=config_version
        )
    groups = []
    points = max_points = 0
    for group in GROUP_ORDER:
        in_group = [s for s in matched if s.group == group]
        had = sum(bool(s.have) for s in in_group)
        groups.append(PostingGroupCount(group=group, total=len(in_group), had=had if profiled else None))
        max_points += weights[group] * len(in_group)
        points += weights[group] * had
    level = PostingMatchLevel(points=points, max_points=max_points, percent=match_percent(points, max_points)) if profiled else None
    return PostingMatch(status="ready", skills=matched, groups=groups, level=level, cv_first=cv_first, config_version=config_version)


# ------------------------------------------------------------------------------------------ #125: so với thị trường

YEARS, SKILL_COUNT, SALARY = "experience_years", "skill_count", "salary"
"""Thước đo trong `meta.cells[...].n_by_measure` của ba so sánh (`MARKET_MEASURE_OF` của schema)."""

BOOTSTRAP_DRAWS = 1000
"""Số lần bootstrap của khoảng tin cậy 95% (AD-26). Cố định để cùng snapshot ra cùng số (#105)."""

SALARY_LOW, SALARY_HIGH = 25.0, 75.0
"""Khoảng giữa của lương (DEC-10, đề xuất ở #136): P25 đến P75, không dùng trung bình."""


@dataclass(frozen=True, slots=True)
class MarketSample:
    """Phân bố của một ô cho ba thước đo: giá trị → số tin có giá trị đó. Tổng mỗi phân bố phải bằng `n_by_measure` của ô."""

    experience_years: Mapping[float, int]
    """Số năm kinh nghiệm tối thiểu mà tin yêu cầu (chỉ tin có ghi)."""
    skill_count: Mapping[float, int]
    """Số kỹ năng nhận diện được của tin (mọi tin đã quét kỹ năng)."""
    salary_vnd_month: Mapping[float, int]
    """Lương công bố đã quy về VND một tháng (chỉ tin có lương dạng số)."""


def _expand(histogram: Mapping[float, int]) -> list[float]:
    out: list[float] = []
    for value, count in sorted(histogram.items()):
        if count < 0:
            raise ValueError(f"Số tin âm ở giá trị {value}.")
        out += [float(value)] * count
    return out


def _half_up(value: float) -> int:
    return math.floor(value + 0.5)


def _seed(snapshot_date: date, cell_id: str, measure: str) -> str:
    """Seed của #105: snapshot, ô và thước đo. Không có đồng hồ, không có thứ tự chạy."""
    return f"{snapshot_date.isoformat()}|{cell_id}|{measure}"


def _pct(value: float | None, cell_id: str) -> Stat:
    shown = value is not None
    return Stat(
        value=value, kind=MeasureKind.PERCENTILE, display=DisplayState.SHOWN if shown else DisplayState.NULL_DATA, cell_id=cell_id
    )


def _percentile_part(
    x: float | None, values: list[float], *, cell_id: str, measure: str, snapshot_date: date, min_sample: int, ci_below_n: int
) -> PostingPercentile:
    if x is None:
        return PostingPercentile(state="not_stated", percentile=None, ci_low=None, ci_high=None)
    n = len(values)
    if suppression_for(MeasureKind.PERCENTILE, n, min_sample=min_sample) is DisplayState.NULL_DATA:
        return PostingPercentile(state="not_enough_data", percentile=_pct(None, cell_id), ci_low=None, ci_high=None)
    draws = BOOTSTRAP_DRAWS if n < ci_below_n else 0
    result: PercentileResult = percentile_rank(values, x, seed=_seed(snapshot_date, cell_id, measure), draws=draws)
    point = _half_up(result.value or 0.0)
    if result.low is None or result.high is None:
        return PostingPercentile(state="compared", percentile=_pct(point, cell_id), ci_low=None, ci_high=None)
    low, high = min(math.floor(result.low), point), max(math.ceil(result.high), point)
    return PostingPercentile(
        state="compared", percentile=_pct(point, cell_id), ci_low=_pct(low, cell_id), ci_high=_pct(min(high, 100), cell_id)
    )


def convert_salary(facts: PostingFacts, fx: PostingFxRate | None) -> PostingSalaryConversion | None:
    """Lương của tin về VND một tháng gross (AD-10): USD nhân tỷ giá của snapshot, theo năm chia 12 (làm tròn nửa lên).

    `None` khi tin không có lương dạng số. Tin USD mà nguồn không có tỷ giá là lỗi của nguồn (`ValueError`), không đoán tỷ giá.
    """
    salary = facts.salary
    if salary is None:
        return None
    rate = 1
    used: PostingFxRate | None = None
    if salary.currency == "usd":
        if fx is None:
            raise ValueError("Tin ghi lương USD mà nguồn không có tỷ giá của snapshot.")
        rate, used = fx.rate, fx
    months = 12 if salary.period == "year" else 1

    def one(amount: int | None) -> int | None:
        return None if amount is None else _half_up(amount * rate / months)

    return PostingSalaryConversion(min_vnd_month=one(salary.min), max_vnd_month=one(salary.max), fx=used)


def _position(converted: PostingSalaryConversion, low: float, high: float) -> str:
    bottom = converted.min_vnd_month if converted.min_vnd_month is not None else converted.max_vnd_month
    top = converted.max_vnd_month if converted.max_vnd_month is not None else converted.min_vnd_month
    assert bottom is not None and top is not None  # PostingSalaryConversion luôn có một đầu
    if top < low:
        return "below"
    if bottom > high:
        return "above"
    return "within"


def _salary_part(
    facts: PostingFacts, values: list[float], *, cell_id: str, min_sample: int, fx: PostingFxRate | None
) -> PostingSalaryComparison:
    converted = convert_salary(facts, fx)
    if converted is None:
        if facts.salary_non_numeric:
            return PostingSalaryComparison(state="not_numeric", position=None, low=None, high=None, converted=None, note=None)
        # #125 AC4: tin không ghi lương là sự thật trung tính, không phải cảnh báo.
        return PostingSalaryComparison(
            state="not_stated", position=None, low=None, high=None, converted=None, note="salary_not_stated"
        )
    if suppression_for(MeasureKind.PERCENTILE, len(values), min_sample=min_sample) is DisplayState.NULL_DATA:
        return PostingSalaryComparison(
            state="not_enough_data", position=None, low=_pct(None, cell_id), high=_pct(None, cell_id), converted=converted, note=None
        )
    calc = PercentileCalculator()
    p25, p75 = calc.percentiles(
        [PercentileRequest(values=tuple(values), percentile=p, seed=cell_id, draws=0) for p in (SALARY_LOW, SALARY_HIGH)]
    )  # type: ignore[misc]
    low, high = _half_up(p25.value or 0.0), _half_up(p75.value or 0.0)
    return PostingSalaryComparison(
        state="compared",
        position=_position(converted, low, high),  # type: ignore[arg-type]
        low=_pct(low, cell_id),
        high=_pct(high, cell_id),
        converted=converted,
        note=None,
    )


def build_market(
    *,
    cell_id: str,
    cell: CellMeta,
    sample: MarketSample,
    facts: PostingFacts,
    posting_skills: Sequence[str],
    snapshot_date: date,
    min_sample: int,
    ci_below_n: int,
    fx: PostingFxRate | None,
) -> PostingMarket:
    """Mục `market` của `posting-check` (#125): ba so sánh trên cùng ô `cell_id`, kèm mã câu "so sánh, không phải phán quyết".

    Args:
        cell_id: ô của so sánh (ô mà `match` đã dùng, sau khi quay về; nhãn quay về ở `meta`).
        cell: `meta.cells[cell_id]`; tổng mỗi phân bố của `sample` phải bằng `cell.n_by_measure` của thước đó, vì "X/30" trên màn
            đọc ở đó.
        sample: phân bố của ô.
        facts: sự kiện của bước một (số năm, lương).
        posting_skills: mã kỹ năng nhận diện của tin (có thể trùng); số kỹ năng là số mã khác nhau.
        snapshot_date: cho seed của khoảng tin cậy (#105).
        min_sample, ci_below_n: ngưỡng mẫu và mốc trên của khoảng tin cậy (`config/rules.toml`).
        fx: tỷ giá của snapshot cho lương USD; `None` khi nguồn không có.
    """
    measures = {YEARS: sample.experience_years, SKILL_COUNT: sample.skill_count, SALARY: sample.salary_vnd_month}
    values = {m: _expand(h) for m, h in measures.items()}
    for measure, vals in values.items():
        if cell.n_by_measure.get(measure) != len(vals):
            raise ValueError(
                f"Phân bố {measure} của ô {cell_id!r} có {len(vals)} tin, nhưng n_by_measure ghi {cell.n_by_measure.get(measure)}."
            )
    common = {"cell_id": cell_id, "snapshot_date": snapshot_date, "min_sample": min_sample, "ci_below_n": ci_below_n}
    years = _percentile_part(
        None if facts.years_min is None else float(facts.years_min), values[YEARS], measure=YEARS, **common  # type: ignore[arg-type]
    )
    skill_count = _percentile_part(
        float(len(dict.fromkeys(posting_skills))), values[SKILL_COUNT], measure=SKILL_COUNT, **common  # type: ignore[arg-type]
    )
    salary = _salary_part(facts, values[SALARY], cell_id=cell_id, min_sample=min_sample, fx=fx)
    return PostingMarket(
        status="ready", cell_id=cell_id, years=years, skill_count=skill_count, salary=salary, note="comparisons_not_verdict"
    )
