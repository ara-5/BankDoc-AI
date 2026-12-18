"""The whole flow in one place. Each step is a plain function, ready to be a graph node."""

from app.checks import run_checks
from app.config import settings
from app.extract import ExtractionFailed, classify, extract
from app.ocr import UnreadableFile, read_document
from app.schemas import DocumentType, IntakeResult, Issue, Status


def process_document(content: bytes) -> IntakeResult:
    ocr = read_document(content)
    if not ocr.text:
        raise UnreadableFile("No text was found in the file.")
    if len(ocr.text) > settings.max_text_chars:
        raise UnreadableFile("The document has too much text to process in one go.")

    kind = DocumentType.OTHER
    data = None
    try:
        kind = classify(ocr.text)
        if kind is DocumentType.OTHER:
            status, issues = Status.UNSUPPORTED, []
        else:
            data = extract(ocr.text, kind)
            issues = run_checks(data, ocr)
            status = Status.NEEDS_REVIEW if issues else Status.ACCEPTED
    except ExtractionFailed as exc:
        status = Status.NEEDS_REVIEW
        issues = [Issue(code="extraction_failed", message=str(exc))]

    return IntakeResult(
        status=status,
        document_type=kind,
        data=data,
        issues=issues,
        pages=ocr.pages,
        ocr_confidence=min(line.confidence for line in ocr.lines),
    )
