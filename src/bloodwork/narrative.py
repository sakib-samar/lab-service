"""Single sentence summary generation."""

from .schemas import Grade, LabValue, Status

MAX_LEN = 140


def _template(values: list[LabValue], grade: Grade) -> str:
    flagged = [v for v in values if v.status not in (Status.NORMAL, Status.UNKNOWN)]
    if not flagged:
        return "all indicators within reference range."
    names = " and ".join(v.name.lower() for v in flagged[:2])
    more = f" and {len(flagged) - 2} more" if len(flagged) > 2 else ""
    tone = "outside" if grade == Grade.UNSTABLE else "marginally beyond"
    return f"indicators largely within tolerance — {names}{more} {tone} reference limits."[:MAX_LEN]


def _anthropic_llm(system: str, user_content) -> str:
    from anthropic import Anthropic

    from .config import settings

    client = Anthropic(api_key=settings.anthropic_api_key, timeout=settings.llm_timeout_seconds)
    msg = client.messages.create(
        model=settings.narrative_model,
        max_tokens=100,
        system=system,
        messages=[{"role": "user", "content": user_content}],
    )
    return "".join(b.text for b in msg.content if b.type == "text")


SYSTEM = (
    "You write a single lowercase sentence (max 130 characters) summarizing lab results "
    "for a patient dashboard. Clinical-neutral tone, no advice, no alarm. "
    "Style example: 'indicators within tolerance — pressure trending high.' "
    "Respond with the sentence only."
)


def summary_line(values: list[LabValue], grade: Grade, llm=None) -> str:
    from .config import settings

    if llm is None:
        if not settings.anthropic_api_key:
            return _template(values, grade)
        llm = _anthropic_llm
    payload = "; ".join(
        f"{v.name}: {v.value} {v.unit} ({v.status.value})" for v in values
    ) + f" | overall grade {grade.value}"
    try:
        line = llm(SYSTEM, payload).strip().strip('"')
        if not line:
            return _template(values, grade)
        return line[:MAX_LEN]
    except Exception:  # noqa: BLE001
        return _template(values, grade)
