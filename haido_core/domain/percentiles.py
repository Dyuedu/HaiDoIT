"""Phép 5: phân vị, mốc và khoảng tin cậy tất định (AD-2, AD-26, #105, dùng cho #125).

`PercentileCalculator.percentiles` là thân hàm duy nhất của phép 5: giá trị ở phân vị `percentile` (0 đến 100, nội suy tuyến tính
giữa hai giá trị liền kề đã xếp, kiểu 7 của Hyndman và Fan) và khoảng tin cậy 95% bằng bootstrap `draws` lần. `draws = 0` là người
gọi chưa muốn khoảng: `low` và `high` là `None`.

`percentile_rank` là phần "mốc" của cùng phép: một giá trị đứng ở phân vị nào của mẫu (hạng giữa: số giá trị nhỏ hơn cộng nửa số
giá trị bằng, chia cỡ mẫu, nhân 100), kèm khoảng bootstrap cùng cách.

Tất định: không đọc đồng hồ, không dùng nguồn ngẫu nhiên chung. `seed` do người gọi đưa (snapshot, ô, thước đo, theo #105) được băm
SHA-256 thành hạt của một `random.Random` riêng, nên cùng đầu vào và cùng seed luôn ra cùng số, ở mọi máy, mọi thứ tự chạy.
Đầu vào sai là `ValueError`: mẫu rỗng, giá trị không hữu hạn, phân vị ngoài [0, 100], `draws` âm. Module chỉ import registry.
"""

import hashlib
import math
import random
from collections.abc import Sequence

from haido_core.domain.registry import (
    OneOrMany,
    PercentileRequest,
    PercentileResult,
    as_batch,
)

CI_LOW = 2.5
"""Phân vị dưới của khoảng 95% trên các lần bootstrap."""
CI_HIGH = 97.5
"""Phân vị trên của khoảng 95%."""


def _rng(seed: str) -> random.Random:
    return random.Random(int.from_bytes(hashlib.sha256(seed.encode("utf-8")).digest()[:8], "big"))


def _check(values: Sequence[float], draws: int) -> list[float]:
    if not values:
        raise ValueError("Mẫu rỗng: không có phân vị.")
    if any(not math.isfinite(v) for v in values):
        raise ValueError("Mọi giá trị của mẫu phải hữu hạn.")
    if draws < 0:
        raise ValueError(f"draws phải từ 0, nhận {draws}.")
    return sorted(values)


def quantile(ordered: Sequence[float], percentile: float) -> float:
    """Giá trị ở phân vị `percentile` của mẫu ĐÃ XẾP (kiểu 7: nội suy tuyến tính)."""
    if not 0.0 <= percentile <= 100.0 or not math.isfinite(percentile):
        raise ValueError(f"percentile phải trong [0, 100], nhận {percentile}.")
    pos = (len(ordered) - 1) * percentile / 100.0
    lo = math.floor(pos)
    hi = min(lo + 1, len(ordered) - 1)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (pos - lo)


def _rank(values: Sequence[float], x: float) -> float:
    below = sum(1 for v in values if v < x)
    equal = sum(1 for v in values if v == x)
    return 100.0 * (below + 0.5 * equal) / len(values)


def percentile_rank(values: Sequence[float], x: float, *, seed: str, draws: int) -> PercentileResult:
    """`x` đứng ở phân vị nào của `values` (hạng giữa, 0 đến 100), kèm khoảng bootstrap 95% khi `draws > 0`."""
    ordered = _check(values, draws)
    if not math.isfinite(x):
        raise ValueError("Giá trị cần xếp hạng phải hữu hạn.")
    value = _rank(ordered, x)
    if draws == 0:
        return PercentileResult(value=value, low=None, high=None)
    rng = _rng(seed)
    n = len(ordered)
    ranks = sorted(_rank(rng.choices(ordered, k=n), x) for _ in range(draws))
    return PercentileResult(value=value, low=quantile(ranks, CI_LOW), high=quantile(ranks, CI_HIGH))


class PercentileCalculator:
    """Thân hàm duy nhất của phép 5."""

    def percentiles(self, requests: OneOrMany[PercentileRequest]) -> OneOrMany[PercentileResult]:
        batch = as_batch(requests)
        if batch is None:
            return self._one(requests)  # type: ignore[arg-type]
        return tuple(self._one(item) for item in batch)

    def _one(self, request: PercentileRequest) -> PercentileResult:
        ordered = _check(request.values, request.draws)
        value = quantile(ordered, request.percentile)
        if request.draws == 0:
            return PercentileResult(value=value, low=None, high=None)
        rng = _rng(request.seed)
        n = len(ordered)
        picks = sorted(quantile(sorted(rng.choices(ordered, k=n)), request.percentile) for _ in range(request.draws))
        return PercentileResult(value=value, low=quantile(picks, CI_LOW), high=quantile(picks, CI_HIGH))
