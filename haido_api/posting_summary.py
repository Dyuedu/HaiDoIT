"""Tóm tắt đầu kết quả và việc tiếp theo của `GET /api/v1/posting-check` (#389, #387; AD-22, AD-10).

Hàm thuần trên chính `PostingCheckData` mà nguồn đã trả: route gắn `data.next_steps` và `data.summary` sau khi nguồn trả, nên nguồn
giả (`fake_market`) và nguồn thật (`stat_market`) cùng có mà không phải sửa hai nguồn. Không đọc chữ của tin, không đọc cơ sở dữ liệu.

- `next_steps`: kỹ năng hồ sơ thiếu, theo thứ tự của `match.skills` (core, common, specific; trong nhóm tỷ lệ giảm dần, rồi mã).
- `summary`: cốt lõi có/tổng, mức đòi hỏi (ngưỡng phân vị ở `[posting_summary]` của `config/rules.toml`), vị trí lương, số dấu hiệu.
"""

from __future__ import annotations

import functools
import tomllib
from dataclasses import dataclass
from pathlib import Path

from haido_api.schemas.posting import (
    DemandCode,
    PostingCheckData,
    PostingMarket,
    PostingSummary,
    next_steps_codes,
    summary_pay_of,
    summary_skills_of,
)
from haido_core.config import DEFAULT_RULES_PATH, ConfigError
from haido_core.domain.envelope import Envelope

_KEYS = ("demand_high_percentile", "demand_low_percentile")


@dataclass(frozen=True, slots=True)
class SummaryThresholds:
    """Ngưỡng phân vị của "mức đòi hỏi" (#389): `high` trở lên là cao hơn tin tương tự, `low` trở xuống là thấp hơn."""

    high: float
    low: float
    config_version: str = "test"


def load_summary_thresholds(path: Path | str | None = None) -> SummaryThresholds:
    """Đọc `[posting_summary]` của `config/rules.toml`: hai số nguyên `0 <= low < high <= 100`. Thiếu hay sai là `ConfigError`.

    `load_rules` bỏ qua bảng nó không biết, nên bảng mới này được kiểm ở đây (không sửa `haido_core/config.py`)."""
    target = Path(path) if path is not None else DEFAULT_RULES_PATH
    try:
        raw = tomllib.loads(target.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        raise ConfigError(f"Không đọc được {target.name} ({type(exc).__name__}).") from exc
    table = raw.get("posting_summary")
    if not isinstance(table, dict) or set(table) != set(_KEYS):
        raise ConfigError(f"Cấu hình phải có bảng posting_summary với đúng các khóa {', '.join(_KEYS)}.")
    high, low = table["demand_high_percentile"], table["demand_low_percentile"]
    if any(isinstance(v, bool) or not isinstance(v, int) for v in (high, low)) or not 0 <= low < high <= 100:
        raise ConfigError("posting_summary: demand_low_percentile và demand_high_percentile là số nguyên, 0 <= low < high <= 100.")
    version = raw.get("config_version")
    return SummaryThresholds(high=high, low=low, config_version=str(version) if version else "unknown")


@functools.cache
def _default_thresholds() -> SummaryThresholds:
    return load_summary_thresholds()


def next_steps_of(data: PostingCheckData) -> list[str]:
    """#387: kỹ năng hồ sơ thiếu theo thứ tự của máy chủ; rỗng khi không có hồ sơ (mọi cờ `have` là `null`)."""
    return next_steps_codes(data.match)


def demand_of(market: PostingMarket, thresholds: SummaryThresholds) -> DemandCode:
    """#389: mức đòi hỏi từ phân vị đã tính của số năm và số kỹ năng. Chỉ thước `compared` được tính."""
    if market.status != "ready":
        return "not_ready"
    values = [
        part.percentile.value
        for part in (market.years, market.skill_count)
        if part is not None and part.state == "compared" and part.percentile is not None and part.percentile.value is not None
    ]
    if not values:
        return "not_enough_data"
    if any(v >= thresholds.high for v in values):
        return "higher"
    if all(v <= thresholds.low for v in values):
        return "lower"
    return "similar"


def build_summary(data: PostingCheckData, thresholds: SummaryThresholds) -> PostingSummary:
    skills, core_had, core_total = summary_skills_of(data.match, data.has_profile)
    ready = data.warnings.status == "ready"
    return PostingSummary(
        skills=skills,
        core_had=core_had,
        core_total=core_total,
        demand=demand_of(data.market, thresholds),
        pay=summary_pay_of(data.market),
        signs=data.warnings.status,
        signs_triggered=sum(s.status == "triggered" for s in data.warnings.signs) if ready else None,
        config_version=thresholds.config_version,
    )


def attach(envelope: Envelope[PostingCheckData], thresholds: SummaryThresholds | None = None) -> Envelope[PostingCheckData]:
    """Gắn `next_steps` và `summary` vào response của nguồn (tính lại từ đầu nếu đã có). Tất định: cùng đầu vào, cùng kết quả."""
    data = envelope.data
    summary = build_summary(data, thresholds or _default_thresholds())
    filled = data.model_copy(update={"next_steps": next_steps_of(data), "summary": summary})
    return envelope.model_copy(update={"data": PostingCheckData.model_validate(filled.model_dump())})
