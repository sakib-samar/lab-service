"""Shared test plumbing: fixture generation and a mock LLM."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session", autouse=True)
def build_fixtures():
    if not (FIXTURES / "normal_cmp.pdf").exists():
        subprocess.run([sys.executable, str(FIXTURES / "generate.py")], check=True)


def mock_llm(system: str, user_content) -> str:
    text = user_content if isinstance(user_content, str) else json.dumps(
        [c.get("type") for c in user_content]
    )
    if "ACME DIAGNOSTICS" in text:
        return json.dumps(
            {
                "meta": {
                    "source_lab": "ACME Diagnostics",
                    "collected_date": "2026-05-01",
                    "reported_date": None,
                },
                "values": [
                    {"name": "Sodium", "value": 139, "unit": "mmol/L", "page": 1,
                     "snippet": "Sodium 139 mmol/L Normal range: 135 - 145 mmol/L",
                     "section": "results", "context": None,
                     "reference_low": 135, "reference_high": 145},
                    {"name": "Potassium", "value": 4.2, "unit": "mmol/L", "page": 1,
                     "snippet": "Potassium 4.2 mmol/L", "section": "results",
                     "context": None, "reference_low": 3.4, "reference_high": 5.3},
                    {"name": "Glucose", "value": 85, "unit": "mg/dL", "page": 1,
                     "snippet": "Glucose 85 mg/dL", "section": "results",
                     "context": None, "reference_low": 70, "reference_high": 99},
                    {"name": "Creatinine", "value": 0.9, "unit": "mg/dL", "page": 1,
                     "snippet": "Creatinine 0.9 mg/dL", "section": "results",
                     "context": None, "reference_low": 0.67, "reference_high": 1.17},
                    {"name": "Calcium", "value": 9.6, "unit": "mg/dL", "page": 1,
                     "snippet": "Calcium 9.6 mg/dL", "section": "results",
                     "context": None, "reference_low": 8.8, "reference_high": 10.4},
                    {"name": "ALT", "value": 30, "unit": "U/L", "page": 1,
                     "snippet": "ALT 30 U/L", "section": "results",
                     "context": None, "reference_low": 0, "reference_high": 70},
                ],
            }
        )
    if "MyPortal" in text:
        return json.dumps(
            {
                "meta": {
                    "source_lab": "MyPortal",
                    "collected_date": "2026-06-01",
                    "reported_date": None,
                },
                "values": [
                    {"name": "LDL Cholesterol", "value": 170, "unit": "mg/dL", "page": 1,
                     "snippet": "Your LDL cholesterol has risen to 170 mg/dL",
                     "section": "narrative",
                     "context": "physician message Jun 02 - separate lipid panel",
                     "reference_low": None, "reference_high": None},
                    {"name": "Uric Acid", "value": 7.9, "unit": "mg/dL", "page": 1,
                     "snippet": "Your uric acid is 7.9 mg/dL", "section": "narrative",
                     "context": "physician message Jun 02",
                     "reference_low": None, "reference_high": None},
                    {"name": "Sodium", "value": 137, "unit": "mmol/L", "page": 1,
                     "snippet": "Sodium 137 mmol/L", "section": "results",
                     "context": None, "reference_low": 135, "reference_high": 145},
                    {"name": "Potassium", "value": 4.0, "unit": "mmol/L", "page": 1,
                     "snippet": "Potassium 4.0 mmol/L", "section": "results",
                     "context": None, "reference_low": 3.4, "reference_high": 5.3},
                    {"name": "Glucose", "value": 96, "unit": "mg/dL", "page": 1,
                     "snippet": "Glucose 96 mg/dL", "section": "results",
                     "context": None, "reference_low": 70, "reference_high": 99},
                    {"name": "Calcium", "value": 10.5, "unit": "mg/dL", "page": 1,
                     "snippet": "Calcium 10.5 mg/dL ... High", "section": "results",
                     "context": None, "reference_low": 8.8, "reference_high": 10.4},
                ],
            }
        )
    # garbage fixture: model correctly finds nothing
    return json.dumps({"meta": {"source_lab": None, "collected_date": None,
                                "reported_date": None}, "values": []})


def mock_narrative_llm(system: str, user_content) -> str:
    return "indicators within tolerance — one value marginally above range."
