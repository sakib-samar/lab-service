from bloodwork.schemas import Grade, LabValue, Provenance, Status
from bloodwork.wellness import compute


def _v(name, value, status, low, high):
    return LabValue(name=name, value=value, unit="x", status=status,
                    reference_low=low, reference_high=high,
                    provenance=Provenance(page=1, snippet=name))


def test_all_normal_is_steady():
    grade, label = compute([_v("a", 5, Status.NORMAL, 0, 10)])
    assert (grade, label) == (Grade.STEADY, "STEADY")


def test_marginal_elevation_is_variable():
    grade, _ = compute([_v("calcium", 10.5, Status.ELEVATED, 8.8, 10.4)])
    assert grade == Grade.VARIABLE


def test_marked_elevation_is_unstable():
    grade, _ = compute([_v("ast", 63, Status.ELEVATED, 0, 45)])
    assert grade == Grade.UNSTABLE


def test_exactly_ten_percent_is_marginal():
    grade, _ = compute([_v("x", 11.0, Status.ELEVATED, 0, 10)])
    assert grade == Grade.VARIABLE


def test_critical_is_always_unstable():
    grade, _ = compute([_v("k", 7.0, Status.CRITICAL, 3.4, 5.3)])
    assert grade == Grade.UNSTABLE


def test_marginal_plus_marked_is_unstable():
    grade, _ = compute([
        _v("calcium", 10.5, Status.ELEVATED, 8.8, 10.4),
        _v("ast", 63, Status.ELEVATED, 0, 45),
    ])
    assert grade == Grade.UNSTABLE
