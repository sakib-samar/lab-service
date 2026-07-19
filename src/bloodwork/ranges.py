"""Deterministic reference ranges and classification."""

from dataclasses import dataclass

from .schemas import Status


@dataclass(frozen=True)
class Ref:
    unit: str
    low: float | None
    high: float | None
    critical_low: float | None = None
    critical_high: float | None = None
    loinc: str | None = None


# Canonical name -> reference. Adult general-population ranges; labs vary.
TABLE: dict[str, Ref] = {
    "sodium": Ref("mmol/L", 135, 145, critical_low=120, critical_high=160, loinc="2951-2"),
    "potassium": Ref("mmol/L", 3.4, 5.3, critical_low=2.5, critical_high=6.5, loinc="2823-3"),
    "chloride": Ref("mmol/L", 98, 107, loinc="2075-0"),
    "carbon dioxide": Ref("mmol/L", 22, 29, loinc="2028-9"),
    "anion gap": Ref("mmol/L", 7, 15, loinc="33037-3"),
    "glucose": Ref("mg/dL", 70, 99, critical_low=54, critical_high=400, loinc="2345-7"),
    "urea nitrogen": Ref("mg/dL", 6.0, 20.0, loinc="3094-0"),
    "creatinine": Ref("mg/dL", 0.67, 1.17, loinc="2160-0"),
    "gfr estimate": Ref("mL/min/1.73m2", 60, None, loinc="98979-8"),
    "calcium": Ref("mg/dL", 8.8, 10.4, critical_low=6.0, critical_high=13.0, loinc="17861-6"),
    "protein total": Ref("g/dL", 6.4, 8.3, loinc="2885-2"),
    "albumin": Ref("g/dL", 3.5, 5.2, loinc="1751-7"),
    "bilirubin total": Ref("mg/dL", None, 1.2, loinc="1975-2"),
    "alkaline phosphatase": Ref("U/L", 40, 150, loinc="6768-6"),
    "ast": Ref("U/L", 0, 45, loinc="1920-8"),
    "alt": Ref("U/L", 0, 70, loinc="1742-6"),
    "hemoglobin a1c": Ref("%", None, 5.6, loinc="4548-4"),
    "estimated average glucose": Ref("mg/dL", None, 117, loinc="27353-2"),
    "total cholesterol": Ref("mg/dL", None, 199, loinc="2093-3"),
    "ldl cholesterol": Ref("mg/dL", None, 129, loinc="13457-7"),
    "hdl cholesterol": Ref("mg/dL", 40, None, loinc="2085-9"),
    "triglycerides": Ref("mg/dL", None, 149, loinc="2571-8"),
    "uric acid": Ref("mg/dL", 3.5, 7.2, loinc="3084-1"),
    "vitamin d 25-oh": Ref("ng/mL", 30, 100, loinc="1989-3"),
    "tsh": Ref("mIU/L", 0.4, 4.5, critical_low=0.01, critical_high=100, loinc="3016-3"),
    "hemoglobin": Ref("g/dL", 12.0, 17.5, critical_low=6.5, critical_high=22.0, loinc="718-7"),
    "hematocrit": Ref("%", 36, 51, loinc="4544-3"),
    "platelets": Ref("10*3/uL", 150, 400, critical_low=20, critical_high=1000, loinc="777-3"),
    "wbc": Ref("10*3/uL", 4.0, 11.0, critical_low=1.0, critical_high=50.0, loinc="6690-2"),
}

ALIASES: dict[str, str] = {
    "co2": "carbon dioxide",
    "carbon dioxide (co2)": "carbon dioxide",
    "bun": "urea nitrogen",
    "urea nitrogen (bun)": "urea nitrogen",
    "egfr": "gfr estimate",
    "gfr": "gfr estimate",
    "protein, total": "protein total",
    "total protein": "protein total",
    "bilirubin, total": "bilirubin total",
    "alk phos": "alkaline phosphatase",
    "hba1c": "hemoglobin a1c",
    "hemoglobin a1c (hba1c)": "hemoglobin a1c",
    "a1c": "hemoglobin a1c",
    "cholesterol total": "total cholesterol",
    "cholesterol, total": "total cholesterol",
    "ldl": "ldl cholesterol",
    "ldl-c": "ldl cholesterol",
    "hdl": "hdl cholesterol",
    "hdl-c": "hdl cholesterol",
    "vitamin d": "vitamin d 25-oh",
    "vitamin d, 25-oh": "vitamin d 25-oh",
    "25-hydroxyvitamin d": "vitamin d 25-oh",
    "white blood cells": "wbc",
    "white blood cell count": "wbc",
    "platelet count": "platelets",
}

# (canonical name, from-unit) -> (to-unit, multiplier). Common conversions only;
# anything else classifies as UNKNOWN rather than converting speculatively.
CONVERSIONS: dict[tuple[str, str], tuple[str, float]] = {
    ("glucose", "mmol/L"): ("mg/dL", 18.0182),
    ("creatinine", "umol/L"): ("mg/dL", 1 / 88.42),
    ("total cholesterol", "mmol/L"): ("mg/dL", 38.67),
    ("ldl cholesterol", "mmol/L"): ("mg/dL", 38.67),
    ("hdl cholesterol", "mmol/L"): ("mg/dL", 38.67),
    ("triglycerides", "mmol/L"): ("mg/dL", 88.57),
}


def canonical(name: str) -> str:
    key = name.strip().lower()
    return ALIASES.get(key, key)


def loinc_for(name: str) -> str | None:
    ref = TABLE.get(canonical(name))
    return ref.loinc if ref else None


def _units_match(a: str, b: str) -> bool:
    return a.replace(" ", "").lower() == b.replace(" ", "").lower()


def classify(
    name: str,
    value: float,
    unit: str,
    doc_low: float | None = None,
    doc_high: float | None = None,
) -> tuple[Status, float | None, float | None]:
    """Return (status, reference_low, reference_high).

    Document-printed ranges (doc_low/doc_high) take precedence for the
    normal/elevated/low boundary; table critical thresholds always apply.
    """
    key = canonical(name)
    ref = TABLE.get(key)

    if ref is not None and not _units_match(unit, ref.unit):
        conv = CONVERSIONS.get((key, unit))
        if conv is not None and _units_match(conv[0], ref.unit):
            value = value * conv[1]
            unit = ref.unit
        else:
            ref = None  # unrecognized unit: don't guess against the table

    low = doc_low if doc_low is not None else (ref.low if ref else None)
    high = doc_high if doc_high is not None else (ref.high if ref else None)

    if low is None and high is None:
        return Status.UNKNOWN, None, None

    if ref is not None:
        if ref.critical_low is not None and value <= ref.critical_low:
            return Status.CRITICAL, low, high
        if ref.critical_high is not None and value >= ref.critical_high:
            return Status.CRITICAL, low, high

    if high is not None and value > high:
        span = (high - low) if low is not None else high
        marked = span > 0 and (value - high) / span > 0.5
        return (Status.HIGH if marked else Status.ELEVATED), low, high
    if low is not None and value < low:
        return Status.LOW, low, high
    return Status.NORMAL, low, high
