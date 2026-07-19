import bloodwork.main as main_module
from bloodwork.config import settings
from conftest import FIXTURES, mock_llm, mock_narrative_llm
from fastapi.testclient import TestClient

client = TestClient(main_module.app)
AUTH = {"Authorization": f"Bearer {settings.service_auth_token}"}


def test_health_no_auth():
    r = client.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}


def test_summarize_rejects_missing_auth():
    r = client.post("/summarize", files={"file": ("a.pdf", b"%PDF-fake")})
    assert r.status_code == 401


def test_summarize_rejects_non_pdf():
    r = client.post("/summarize", headers=AUTH, files={"file": ("a.txt", b"hello")})
    assert r.status_code == 400


def test_summarize_end_to_end(monkeypatch):
    monkeypatch.setattr(
        main_module, "summarize",
        lambda data: __import__("bloodwork.extraction", fromlist=["summarize"]).summarize(
            data, llm=mock_llm, narrative_llm=mock_narrative_llm
        ),
    )
    pdf = (FIXTURES / "mychart_style.pdf").read_bytes()
    r = client.post("/summarize", headers=AUTH, files={"file": ("labs.pdf", pdf)})
    assert r.status_code == 200
    body = r.json()
    assert body["wellness"]["grade"] == "II"
    assert len(body["narrative_values"]) == 2
    assert body["values"][0]["provenance"]["snippet"]


def test_garbage_pdf_is_422(monkeypatch):
    monkeypatch.setattr(
        main_module, "summarize",
        lambda data: __import__("bloodwork.extraction", fromlist=["summarize"]).summarize(
            data, llm=mock_llm, narrative_llm=mock_narrative_llm
        ),
    )
    pdf = (FIXTURES / "garbage.pdf").read_bytes()
    r = client.post("/summarize", headers=AUTH, files={"file": ("junk.pdf", pdf)})
    assert r.status_code == 422
