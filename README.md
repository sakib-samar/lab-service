# Bloodwork Summarization Service

Stateless Python microservice that accepts a lab report , extracts values with an LLM, classifies them against reference ranges, and returns  JSON matching.

Design rules (see PLAN.md for full rationale):

- The LLM extracts `{name, value, unit}` only. Status is assigned afterwards.
- Values quoted in physician messages go to `narrative_values`, carry no status, and never affect the wellness grade. Structured results and doctor commentary are different things.
- Every value carries provenance.


## Setup

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
pytest
```

## Smoke test with a real document

```bash
python live_check.py path/to/labs.pdf
```

## Run the service

```bash
uvicorn bloodwork.main:app --app-dir src --reload
curl -s -X POST http://localhost:8000/summarize \
  -H "Authorization: Bearer $SERVICE_AUTH_TOKEN" \
  -F "file=@labs.pdf" | python -m json.tool
```

`GET /health` needs no auth. Docker: `docker build -t bloodwork . && docker run --env-file .env -p 8000:8000 bloodwork`.
