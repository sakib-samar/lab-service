from .schemas import Grade, LabValue, Status

MARGINAL_FRACTION = 0.10  # <=10% beyond a reference bound is marginal


def _deviation_fraction(v: LabValue) -> float:
    """How far beyond the nearest bound, as a fraction of the reference span."""
    low, high = v.reference_low, v.reference_high
    if low is not None and high is not None and high > low:
        span = high - low
    elif high is not None and high > 0:
        span = high
    elif low is not None and low > 0:
        span = low
    else:
        return 0.0
    if high is not None and v.value > high:
        return (v.value - high) / span
    if low is not None and v.value < low:
        return (low - v.value) / span
    return 0.0


def compute(values: list[LabValue]) -> tuple[Grade, str]:
    if not values:
        return Grade.VARIABLE, "VARIABLE"
    worst = Grade.STEADY
    for v in values:
        if v.status == Status.CRITICAL:
            return Grade.UNSTABLE, "UNSTABLE"
        if v.status in (Status.ELEVATED, Status.HIGH, Status.LOW):
            if _deviation_fraction(v) > MARGINAL_FRACTION:
                worst = Grade.UNSTABLE
            elif worst == Grade.STEADY:
                worst = Grade.VARIABLE
    label = {Grade.STEADY: "STEADY", Grade.VARIABLE: "VARIABLE", Grade.UNSTABLE: "UNSTABLE"}
    return worst, label[worst]
