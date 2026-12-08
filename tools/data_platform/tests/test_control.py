import pytest

from tools.data_platform.control import admit_cutover, replay_dates


def test_backfill_is_explicit_and_bounded():
    assert replay_dates("2026-12-01", "2026-12-03") == [
        "2026-12-01",
        "2026-12-02",
        "2026-12-03",
    ]
    with pytest.raises(ValueError):
        replay_dates("2026-12-03", "2026-12-01")


def test_cutover_requires_consecutive_matching_snapshots_and_cost_pilot():
    evidence = {
        "source": "zalo",
        "snapshots": [
            {"snapshot_id": f"2026-12-0{i}", "matched": True, "rollback_tested": True}
            for i in range(1, 8)
        ],
        "pilot_days": 3,
        "projected_monthly_usd": 49,
        "api_contract_passed": True,
    }
    admit_cutover(evidence, warehouse=True)
    for change in [
        {"projected_monthly_usd": 51},
        {"pilot_days": 0},
        {"api_contract_passed": False},
        {"snapshots": evidence["snapshots"][::2]},
    ]:
        with pytest.raises(ValueError):
            admit_cutover(dict(evidence, **change), warehouse=True)
