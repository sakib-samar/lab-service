
"""Generate lab report PDFs. Run: python tests/fixtures/generate.py"""

from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

OUT = Path(__file__).parent


def _lines(c, lines, x=72, y=720, dy=16):
    for line in lines:
        c.drawString(x, y, line)
        y -= dy
    return y


def normal_cmp(path: Path):
    c = canvas.Canvas(str(path), pagesize=letter)
    c.setFont("Helvetica", 10)
    _lines(
        c,
        [
            "ACME DIAGNOSTICS - Comprehensive Metabolic Panel",
            "Patient: Jane Fixture   DOB: 01/01/1980   Collected: 2026-05-01",
            "Result status: Final",
            "",
            "Sodium              139 mmol/L    Normal range: 135 - 145 mmol/L",
            "Potassium           4.2 mmol/L    Normal range: 3.4 - 5.3 mmol/L",
            "Glucose             85 mg/dL      Normal range: 70 - 99 mg/dL",
            "Creatinine          0.9 mg/dL     Normal range: 0.67 - 1.17 mg/dL",
            "Calcium             9.6 mg/dL     Normal range: 8.8 - 10.4 mg/dL",
            "ALT                 30 U/L        Normal range: 0 - 70 U/L",
        ],
    )
    c.save()


def mychart_style(path: Path):
    """Structured results interleaved with physician messages quoting a
    DIFFERENT panel's values — the format real Epic/MyChart exports use."""
    c = canvas.Canvas(str(path), pagesize=letter)
    c.setFont("Helvetica", 10)
    _lines(
        c,
        [
            "MyPortal - Test Details: Basic Metabolic Panel",
            "Patient: Sam Fixture   Collected: 2026-06-01",
            "",
            "Alex Testman, MD - Jun 02, 9:15 AM",
            "Sam, I reviewed your labs. Your LDL cholesterol has risen to 170 mg/dL,",
            "up from 150 mg/dL last year. Your uric acid is 7.9 mg/dL, which is",
            "mildly elevated. We will discuss options at your next visit.",
            "",
            "Results",
            "Sodium              137 mmol/L    Normal range: 135 - 145 mmol/L",
            "Potassium           4.0 mmol/L    Normal range: 3.4 - 5.3 mmol/L",
            "Glucose             96 mg/dL      Normal range: 70 - 99 mg/dL",
            "Calcium             10.5 mg/dL    Normal range: 8.8 - 10.4 mg/dL   High",
        ],
    )
    c.save()


def garbage(path: Path):
    c = canvas.Canvas(str(path), pagesize=letter)
    c.setFont("Helvetica", 10)
    _lines(c, ["Lorem ipsum dolor sit amet, consectetur adipiscing elit."] * 12)
    c.save()


if __name__ == "__main__":
    normal_cmp(OUT / "normal_cmp.pdf")
    mychart_style(OUT / "mychart_style.pdf")
    garbage(OUT / "garbage.pdf")
    print("fixtures written to", OUT)
