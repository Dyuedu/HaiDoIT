"""AD-2, AD-26, #105 — phép 5: phân vị, mốc (hạng giữa) và khoảng tin cậy bootstrap tất định (dùng cho #125)."""

import math

import pytest

from haido_core.domain.percentiles import (
    PercentileCalculator,
    percentile_rank,
    quantile,
)
from haido_core.domain.registry import PercentileRequest, PercentileResult


def test_ad2_phep5_phan_vi_kieu_7_noi_suy_tuyen_tinh() -> None:
    calc = PercentileCalculator()
    one = calc.percentiles(PercentileRequest(values=(5.0, 1.0, 3.0, 2.0, 4.0), percentile=25.0, seed="s", draws=0))
    assert one == PercentileResult(value=2.0, low=None, high=None)
    batch = calc.percentiles(
        [PercentileRequest(values=(1.0, 2.0, 3.0, 4.0), percentile=p, seed="s", draws=0) for p in (0.0, 50.0, 75.0, 100.0)]
    )
    assert [r.value for r in batch] == [1.0, 2.5, 3.25, 4.0]


def test_ad26_phep5_hang_giua_dem_nua_so_bang_nhau() -> None:
    result = percentile_rank([1.0, 2.0, 2.0, 3.0], 2.0, seed="s", draws=0)
    assert result == PercentileResult(value=50.0, low=None, high=None)
    assert percentile_rank([1.0, 2.0], 0.0, seed="s", draws=0).value == 0.0
    assert percentile_rank([1.0, 2.0], 9.0, seed="s", draws=0).value == 100.0


def test_ad26_gh105_cung_seed_cung_khoang_va_khoang_bao_diem() -> None:
    values = [float(v % 7) for v in range(40)]
    a = percentile_rank(values, 3.0, seed="2026-11-03|vn.backend.junior|skill_count", draws=500)
    b = percentile_rank(list(reversed(values)), 3.0, seed="2026-11-03|vn.backend.junior|skill_count", draws=500)
    assert a == b  # không phụ thuộc thứ tự đầu vào hay lần chạy
    assert a.low is not None and a.high is not None and a.value is not None
    assert 0.0 <= a.low <= a.value <= a.high <= 100.0
    q1 = PercentileCalculator().percentiles(PercentileRequest(values=tuple(values), percentile=50.0, seed="x", draws=300))
    q2 = PercentileCalculator().percentiles(PercentileRequest(values=tuple(values), percentile=50.0, seed="x", draws=300))
    assert q1 == q2 and q1.low is not None and q1.low <= q1.value <= q1.high  # type: ignore[operator]


@pytest.mark.parametrize(
    "call",
    [
        lambda: percentile_rank([], 1.0, seed="s", draws=0),
        lambda: percentile_rank([1.0, math.nan], 1.0, seed="s", draws=0),
        lambda: percentile_rank([1.0], math.inf, seed="s", draws=0),
        lambda: percentile_rank([1.0], 1.0, seed="s", draws=-1),
        lambda: quantile([1.0, 2.0], 101.0),
    ],
)
def test_ad2_phep5_dau_vao_sai_la_value_error(call) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(ValueError):
        call()
