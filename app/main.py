"""Step 4, FastAPI: the service the agent will call."""

from typing import Annotated

from fastapi import FastAPI, File, HTTPException, UploadFile

from app.config import settings
from app.extract import ModelUnavailable
from app.ocr import UnreadableFile, UnsupportedFile
from app.pipeline import process_document
from app.schemas import IntakeResult

app = FastAPI(title="BankDoc AI", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "model": settings.model}


# A plain `def`, so FastAPI runs the slow OCR and model calls in a worker thread.
@app.post(
    "/documents/extract",
    responses={
        413: {"description": "File too large"},
        415: {"description": "Not a PDF, PNG or JPEG"},
        422: {"description": "File cannot be read"},
        503: {"description": "Ollama is not available"},
    },
)
def extract_document(
    file: Annotated[UploadFile, File(description="A payslip or bank statement: PDF, PNG or JPEG")],
) -> IntakeResult:
    content = file.file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(413, f"The limit is {settings.max_upload_bytes // 1024**2} MB.")
    try:
        return process_document(content)
    except UnsupportedFile as exc:
        raise HTTPException(415, str(exc)) from exc
    except UnreadableFile as exc:
        raise HTTPException(422, str(exc)) from exc
    except ModelUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc
