from datetime import date, timedelta

from haido_core.steps.itnavi_evidence import Night, meets_criteria


def test_dat8_requires_three_consecutive_complete_nights() -> None:
    start = date(2026, 12, 4)
    passing = [
        Night(start, True, 480, 15),
        Night(start + timedelta(days=1), True, 470, 21),
        Night(start + timedelta(days=2), True, 495, 10),
    ]
    assert meets_criteria(passing)
    assert not meets_criteria(passing[:-1])
    assert not meets_criteria([*passing[:-1], Night(start + timedelta(days=3), True, 495, 10)])
    assert not meets_criteria([*passing[:-1], Night(start + timedelta(days=2), False, 495, 10)])
    assert not meets_criteria([*passing[:-1], Night(start + timedelta(days=2), True, 530, 10)])
    assert not meets_criteria([*passing[:-1], Night(start + timedelta(days=2), True, 480, 48)])
