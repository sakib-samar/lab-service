
import pytest
from bloodwork.extraction import ExtractionError, read_pdf, summarize
from bloodwork.schemas import Grade, Status
from conftest import FIXTURES, mock_llm, mock_narrative_llm


def _pdf(name):
    return (FIXTURES / name).read_bytes()


def test_text_extraction_layer():
    text, images, pages = read_pdf(_pdf("normal_cmp.pdf"))
    assert pages == 1 and images == [] and "Sodium" in text


def test_normal_cmp_all_steady():
    s = summarize(_pdf("normal_cmp.pdf"), llm=mock_llm, narrative_llm=mock_narrative_llm)
    assert len(s.values) == 6
    assert all(v.status == Status.NORMAL for v in s.values)
    assert s.wellness.grade == Grade.STEADY
    assert s.narrative_values == []
    assert s.meta.extraction_method == "text"
    assert all(v.provenance.snippet for v in s.values)


def test_mychart_narrative_separation():
    s = summarize(_pdf("mychart_style.pdf"), llm=mock_llm, narrative_llm=mock_narrative_llm)
    structured = {v.name for v in s.values}
    narrative = {n.name for n in s.narrative_values}
    assert "LDL Cholesterol" in narrative and "Uric Acid" in narrative
    assert "LDL Cholesterol" not in structured
    # marginal calcium elevation -> VARIABLE, and narrative LDL 170 must NOT
    # drag the grade to UNSTABLE
    assert s.wellness.grade == Grade.VARIABLE
    assert any("narrative" in w for w in s.warnings)


def test_garbage_pdf_raises():
    with pytest.raises(ExtractionError):
        summarize(_pdf("garbage.pdf"), llm=mock_llm, narrative_llm=mock_narrative_llm)


def test_llm_retry_then_fail():
    calls = {"n": 0}

    def bad_llm(system, content):
        calls["n"] += 1
        return "this is not json"

    with pytest.raises(ExtractionError):
        summarize(_pdf("normal_cmp.pdf"), llm=bad_llm, narrative_llm=mock_narrative_llm)
    assert calls["n"] == 2  # exactly one retry
