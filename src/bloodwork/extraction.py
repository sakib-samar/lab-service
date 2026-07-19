import base64
import json
from datetime import UTC, datetime

import fitz  # pymupdf

from . import narrative, ranges, wellness
from .schemas import (
    BloodworkSummary,
    LabValue,
    NarrativeValue,
    Provenance,
    RawExtraction,
    ReportMeta,
    Status,
    Trend,
)

MIN_TEXT_CHARS = 200

SYSTEM_PROMPT = """You extract laboratory values from patient lab report documents.
Respond with ONLY a JSON object, no markdown fences, no preamble, matching:

{
  "meta": {"source_lab": str|null, "collected_date": "YYYY-MM-DD"|null, "reported_date": "YYYY-MM-DD"|null},
  "values": [
    {"name": str, "value": number, "unit": str, "page": int, "snippet": str (<=200 chars, verbatim from document),
     "section": "results"|"narrative", "context": str|null,
     "reference_low": number|null, "reference_high": number|null}
  ]
}

Rules:
- Extract only what is printed. Do not infer, compute, or normalize values. If a value is illegible, omit it.
- section="results" ONLY for values in the document's structured results area (tables, range bars, result listings).
- A value mentioned in a doctor's message, letter, or commentary is section="narrative" even if it looks like a lab result. For narrative values, set context to a short description (e.g. "physician message Jun 23 - separate lipid panel").
- reference_low/reference_high: the range AS PRINTED next to the value, if any; otherwise null. "below 117" means reference_high=117, reference_low=null.
- snippet must be verbatim text from the document containing the value.
- Extract each distinct measurement once per section. Qualitative results (e.g. "negative") are omitted."""


class ExtractionError(Exception):
    pass


def _anthropic_llm(system: str, user_content) -> str:
    from anthropic import Anthropic

    from .config import settings

    if not settings.anthropic_api_key:
        raise ExtractionError(
            "ANTHROPIC_API_KEY is not set; live extraction unavailable."
        )
    client = Anthropic(api_key=settings.anthropic_api_key, timeout=settings.llm_timeout_seconds)
    msg = client.messages.create(
        model=settings.extraction_model,
        max_tokens=8000,
        system=system,
        messages=[{"role": "user", "content": user_content}],
    )
    return "".join(b.text for b in msg.content if b.type == "text")


def read_pdf(data: bytes) -> tuple[str, list[bytes], int]:
    """Return (text, page_images_if_needed, page_count)."""
    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as e:  # noqa: BLE001
        raise ExtractionError(f"Unreadable PDF: {e}") from e
    pages = doc.page_count
    text_parts = []
    for i, page in enumerate(doc):
        t = page.get_text().strip()
        if t:
            text_parts.append(f"--- page {i + 1} ---\n{t}")
    text = "\n\n".join(text_parts)
    images: list[bytes] = []
    if len(text) < MIN_TEXT_CHARS:
        for page in doc:
            pix = page.get_pixmap(dpi=150)
            images.append(pix.tobytes("png"))
    doc.close()
    return text, images, pages


def _user_content(text: str, images: list[bytes]):
    if not images:
        return f"Extract all laboratory values from this lab report:\n\n{text}"
    content = [
        {"type": "text", "text": "Extract all laboratory values from this lab report (scanned pages follow):"}
    ]
    for img in images:
        content.append(
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/png",
                    "data": base64.b64encode(img).decode(),
                },
            }
        )
    return content


def _parse_raw(payload: str) -> RawExtraction:
    cleaned = payload.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return RawExtraction.model_validate(json.loads(cleaned))


def extract_raw(text: str, images: list[bytes], llm=None) -> RawExtraction:
    llm = llm or _anthropic_llm
    content = _user_content(text, images)
    payload = llm(SYSTEM_PROMPT, content)
    try:
        return _parse_raw(payload)
    except Exception as first_error:  # noqa: BLE001
        retry_content = (
            f"{content if isinstance(content, str) else 'See prior request.'}\n\n"
            f"Your previous response failed validation: {first_error}\n"
            "Respond again with ONLY the corrected JSON object."
        )
        payload = llm(SYSTEM_PROMPT, retry_content)
        try:
            return _parse_raw(payload)
        except Exception as second_error:  # noqa: BLE001
            raise ExtractionError(
                f"Extraction failed validation after retry: {second_error}"
            ) from second_error


def summarize(pdf_bytes: bytes, llm=None, narrative_llm=None) -> BloodworkSummary:
    text, images, pages = read_pdf(pdf_bytes)
    raw = extract_raw(text, images, llm=llm)

    warnings: list[str] = []
    values: list[LabValue] = []
    narrative_values: list[NarrativeValue] = []

    for rv in raw.values:
        prov = Provenance(page=rv.page, snippet=rv.snippet[:200])
        if rv.section == "narrative":
            narrative_values.append(
                NarrativeValue(
                    name=rv.name,
                    value=rv.value,
                    unit=rv.unit,
                    context=(rv.context or "mentioned in document narrative")[:200],
                    provenance=prov,
                )
            )
            continue
        status, low, high = ranges.classify(
            rv.name, rv.value, rv.unit, doc_low=rv.reference_low, doc_high=rv.reference_high
        )
        if status == Status.UNKNOWN:
            warnings.append(f"No reference range on file for '{rv.name}'; status set to unknown.")
        values.append(
            LabValue(
                name=rv.name,
                loinc=ranges.loinc_for(rv.name),
                value=rv.value,
                unit=rv.unit,
                status=status,
                reference_low=low,
                reference_high=high,
                trend=Trend.NONE,
                provenance=prov,
            )
        )

    if not values:
        raise ExtractionError("No structured lab values found in document.")

    if narrative_values:
        warnings.append(
            f"{len(narrative_values)} value(s) referenced in document narrative are not part of "
            "this report's structured results; excluded from wellness computation."
        )

    grade, label = wellness.compute(values)
    summary_line = narrative.summary_line(values, grade, llm=narrative_llm)

    return BloodworkSummary(
        meta=ReportMeta(
            source_lab=raw.meta.source_lab,
            collected_date=raw.meta.collected_date,
            reported_date=raw.meta.reported_date,
            document_pages=pages,
            extraction_method="vision" if images else "text",
        ),
        values=values,
        narrative_values=narrative_values,
        trends=[],
        wellness={"grade": grade, "label": label, "summary": summary_line},
        generated_at=datetime.now(UTC),
        warnings=warnings,
    )
