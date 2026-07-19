"""The frozen data contract."""

from datetime import date, datetime
from enum import Enum

from pydantic import BaseModel, Field


class Status(str, Enum):
    NORMAL = "normal"
    ELEVATED = "elevated"
    HIGH = "high"
    LOW = "low"
    CRITICAL = "critical"
    UNKNOWN = "unknown"  # extracted but no range on file — never guess


class Trend(str, Enum):
    UP = "up"
    DOWN = "down"
    STEADY = "steady"
    NONE = "none"


class Grade(str, Enum):
    STEADY = "I"
    VARIABLE = "II"
    UNSTABLE = "III"


class Provenance(BaseModel):
    page: int
    snippet: str = Field(max_length=200)


class NarrativeValue(BaseModel):
    """A value quoted in physician messages — NOT a structured result of this
    report. No status field: narrative values are never classified or graded."""

    name: str
    value: float
    unit: str
    context: str = Field(max_length=200)
    provenance: Provenance


class LabValue(BaseModel):
    name: str
    loinc: str | None = None
    value: float
    unit: str
    status: Status  # set by ranges.classify(), never by the LLM
    reference_low: float | None = None
    reference_high: float | None = None
    trend: Trend = Trend.NONE
    provenance: Provenance


class TrendPoint(BaseModel):
    date: date
    value: float


class TrendSeries(BaseModel):
    metric: str
    unit: str
    points: list[TrendPoint]
    within_range: bool


class WellnessIndex(BaseModel):
    grade: Grade
    label: str
    summary: str = Field(max_length=140)


class ReportMeta(BaseModel):
    source_lab: str | None = None
    collected_date: date | None = None
    reported_date: date | None = None
    document_pages: int
    extraction_method: str  # "text" | "vision"


class BloodworkSummary(BaseModel):
    meta: ReportMeta
    values: list[LabValue]
    narrative_values: list[NarrativeValue]
    trends: list[TrendSeries]
    wellness: WellnessIndex
    generated_at: datetime
    warnings: list[str]


# ---- intermediate shape returned by the extraction LLM (internal only) ----


class RawValue(BaseModel):
    name: str
    value: float
    unit: str
    page: int
    snippet: str = Field(max_length=200)
    section: str  # "results" | "narrative"
    context: str | None = None
    reference_low: float | None = None  # range AS PRINTED in the document, if any
    reference_high: float | None = None


class RawMeta(BaseModel):
    source_lab: str | None = None
    collected_date: date | None = None
    reported_date: date | None = None


class RawExtraction(BaseModel):
    meta: RawMeta
    values: list[RawValue]
