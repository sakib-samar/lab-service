"""FastAPI app. Stateless: Bloodwork to JSON conversion."""

import secrets

from fastapi import Depends, FastAPI, HTTPException, Request, UploadFile

from .config import settings
from .extraction import ExtractionError, summarize
from .schemas import BloodworkSummary

app = FastAPI(title="Bloodwork Summarization Service", version="0.1.0")


def require_auth(request: Request) -> None:
    header = request.headers.get("authorization", "")
    expected = f"Bearer {settings.service_auth_token}"
    if not secrets.compare_digest(header, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing bearer token")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/summarize", response_model=BloodworkSummary, dependencies=[Depends(require_auth)])
async def summarize_endpoint(file: UploadFile) -> BloodworkSummary:
    data = await file.read()
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"File exceeds {settings.max_upload_mb} MB")
    if not data.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="File is not a PDF")
    try:
        return summarize(data)
    except ExtractionError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
