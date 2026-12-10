"""Số của ô cho dấu hiệu D1 và D3 của `posting-check` (#126, FR-31), đọc từ cùng phân bố mà mục `market` (#125) đã dùng.

Hàm thuần, dùng chung cho nguồn giả và nguồn `stat` (AD-22: máy chủ tính, web chỉ in), nên hai nguồn không lệch nhau. P90, P75 của
số kỹ năng và P25 của lương là phép 5 kiểu 7 (`PercentileCalculator`, không bootstrap). Dưới ngưỡng mẫu thì `null_data` theo
`suppression_for`, và dấu hiệu tương ứng thành `not_enough_data` ở `posting_warnings`. P25 lương làm tròn nửa lên như
`market.salary.low`, nên D3 so cùng con số mà màn in. Lương của tin quy đổi bằng chính `convert_salary` của mục `market`, rồi rút về một
giá trị so sánh bằng `posting_salary_value` (DEC-10, người dùng chốt 2026-12-10), cùng hàm với `market.salary`: D3 bắn theo giá trị ấy.
`salary_ceiling_vnd_month` vẫn là mức cao nhất tin ghi, để màn hiện cạnh giá trị so sánh. Tin ghi lương ngoại tệ mà nguồn không có tỷ giá,
hoặc lương 0, thì không có giá trị nào (không đoán tỷ giá).
"""

import math
from collections.abc import Mapping, Sequence

from haido_api.posting_match import MarketSample, convert_salary, posting_salary_value
from haido_api.posting_warnings import MarketSignInputs
from haido_api.schemas.posting import PostingFacts, PostingFxRate
from haido_core.domain.display_policy import DisplayState, MeasureKind, suppression_for
from haido_core.domain.envelope import Stat
from haido_core.domain.percentiles import PercentileCalculator
from haido_core.domain.registry import PercentileRequest, PercentileResult

__all__ = ["market_sign_inputs"]


def _values(histogram: Mapping[float, int]) -> list[float]:
    out: list[float] = []
    for value, count in sorted(histogram.items()):
        out += [float(value)] * count
    return out


def _at(values: list[float], marks: Sequence[float], *, cell_id: str, min_sample: int, round_half_up: bool = False) -> list[Stat]:
    if suppression_for(MeasureKind.PERCENTILE, len(values), min_sample=min_sample) is DisplayState.NULL_DATA:
        return [Stat(value=None, kind=MeasureKind.PERCENTILE, display=DisplayState.NULL_DATA, cell_id=cell_id) for _ in marks]
    results = PercentileCalculator().percentiles(
        [PercentileRequest(values=tuple(values), percentile=mark, seed=cell_id, draws=0) for mark in marks]
    )
    assert isinstance(results, tuple)
    out = []
    for result in results:
        assert isinstance(result, PercentileResult) and result.value is not None
        value = float(math.floor(result.value + 0.5)) if round_half_up else result.value
        out.append(Stat(value=value, kind=MeasureKind.PERCENTILE, display=DisplayState.SHOWN, cell_id=cell_id))
    return out


def market_sign_inputs(
    sample: MarketSample, *, cell_id: str, min_sample: int, facts: PostingFacts, fx: PostingFxRate | None,
    upto_factor: float | None = None,
) -> MarketSignInputs:
    """`MarketSignInputs` của ô `cell_id` (ô của mục `market`) cho `build_warnings`."""
    p90, p75 = _at(_values(sample.skill_count), (90.0, 75.0), cell_id=cell_id, min_sample=min_sample)
    (p25,) = _at(_values(sample.salary_vnd_month), (25.0,), cell_id=cell_id, min_sample=min_sample, round_half_up=True)
    ceiling: int | None = None
    compared: int | None = None
    salary = facts.salary
    if salary is not None and not (salary.currency == "usd" and fx is None):
        converted = convert_salary(facts, fx)
        if converted is not None:
            compared = posting_salary_value(converted, upto_factor)  # cùng hàm với `market.salary` (DEC-10, #191)
            if compared is not None:  # lương 0 không có giá trị nào
                ceiling = converted.max_vnd_month if converted.max_vnd_month is not None else converted.min_vnd_month
    return MarketSignInputs(
        p90_skill_count=p90, p75_skill_count=p75, p25_salary=p25, salary_ceiling_vnd_month=ceiling, salary_compared_vnd_month=compared
    )
