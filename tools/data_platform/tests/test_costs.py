import pytest

from tools.data_platform.costs import cost_report


def test_cost_pilot_includes_every_component_and_rejects_unmeasured_days():
    report = cost_report(
        {
            "days": [
                {
                    "date": f"2026-12-0{i}",
                    "spark": 0.5,
                    "bigquery": 0.1,
                    "storage": 0.1,
                    "network": 0.1,
                }
                for i in (1, 2, 3)
            ],
            "fixed_monthly_usd": 2,
        }
    )
    assert report["pilot_days"] == 3
    assert report["projected_monthly_usd"] == pytest.approx(26.8)
    assert report["within_target"] is True
    with pytest.raises(ValueError):
        cost_report(
            {"days": [{"date": "2026-12-01", "spark": 0.1}], "fixed_monthly_usd": 0}
        )
