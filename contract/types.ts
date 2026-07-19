// Mirror of src/bloodwork/schemas.py

export type Status = "normal" | "elevated" | "high" | "low" | "critical" | "unknown";
export type Trend = "up" | "down" | "steady" | "none";
export type Grade = "I" | "II" | "III";

export interface Provenance {
  page: number;
  snippet: string;
}

export interface NarrativeValue {
  name: string;
  value: number;
  unit: string;
  context: string;
  provenance: Provenance;
}

export interface LabValue {
  name: string;
  loinc: string | null;
  value: number;
  unit: string;
  status: Status;
  reference_low: number | null;
  reference_high: number | null;
  trend: Trend;
  provenance: Provenance;
}

export interface TrendPoint {
  date: string; // YYYY-MM-DD
  value: number;
}

export interface TrendSeries {
  metric: string;
  unit: string;
  points: TrendPoint[];
  within_range: boolean;
}

export interface WellnessIndex {
  grade: Grade;
  label: string; // "STEADY" | "VARIABLE" | "UNSTABLE"
  summary: string;
}

export interface ReportMeta {
  source_lab: string | null;
  collected_date: string | null;
  reported_date: string | null;
  document_pages: number;
  extraction_method: "text" | "vision";
}

export interface BloodworkSummary {
  meta: ReportMeta;
  values: LabValue[];
  narrative_values: NarrativeValue[];
  trends: TrendSeries[];
  wellness: WellnessIndex;
  generated_at: string;
  warnings: string[];
}
