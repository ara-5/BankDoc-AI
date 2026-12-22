"""Step 1, OCR: file bytes -> text that keeps the page layout."""

import io
import threading
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
import pypdfium2 as pdfium
from PIL import Image, ImageOps

from app.config import settings

_PDF_DPI = 200
_lock = threading.Lock()  # PDFium is not thread-safe, and one OCR run already uses every core


class UnsupportedFile(ValueError):
    """Not a PDF, PNG or JPEG."""


class UnreadableFile(ValueError):
    """Right kind of file, but damaged, locked or too large to process."""


@dataclass(frozen=True)
class OcrLine:
    text: str
    confidence: float
    left: float
    right: float
    top: float
    bottom: float

    @property
    def middle(self) -> float:
        return (self.top + self.bottom) / 2


@dataclass(frozen=True)
class OcrResult:
    text: str
    lines: list[OcrLine]
    pages: int


def read_document(content: bytes) -> OcrResult:
    with _lock:
        pages = [_ocr_page(image) for image in _load_pages(content)]
    return OcrResult(
        text="\n\n".join(layout_text(lines) for lines in pages).strip(),
        lines=[line for lines in pages for line in lines],
        pages=len(pages),
    )


def _load_pages(content: bytes) -> list[Image.Image]:
    # Trust the file's first bytes, not the name or content type the client sent.
    if content.startswith(b"%PDF-"):
        return _pdf_pages(content)
    if content.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
        try:
            image = Image.open(io.BytesIO(content), formats=["PNG", "JPEG"])
            _check_pixels(image.width * image.height)
            return [ImageOps.exif_transpose(image).convert("RGB")]
        except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
            raise UnreadableFile("The image is damaged or too large.") from exc
    raise UnsupportedFile("Only PDF, PNG and JPEG files are supported.")


def _pdf_pages(content: bytes) -> list[Image.Image]:
    try:
        with pdfium.PdfDocument(content) as pdf:
            if not 1 <= len(pdf) <= settings.max_pages:
                raise UnreadableFile(
                    f"The PDF has {len(pdf)} pages; the limit is {settings.max_pages}."
                )
            scale = _PDF_DPI / 72
            images = []
            for page in pdf:
                width, height = page.get_size()
                _check_pixels(width * height * scale**2)
                images.append(page.render(scale=scale).to_pil().convert("RGB"))
            return images
    except pdfium.PdfiumError as exc:
        raise UnreadableFile("The PDF is damaged or password protected.") from exc


def _check_pixels(pixels: float) -> None:
    if pixels > settings.max_pixels:
        raise UnreadableFile("The page is too large to process.")


_MODELS = Path(__file__).resolve().parent.parent / "models"


@lru_cache(maxsize=1)
def _engine():
    from rapidocr_onnxruntime import RapidOCR  # loads the models, so only on first use

    if not settings.ocr_english_model:
        return RapidOCR()
    return RapidOCR(
        rec_model_path=str(_MODELS / "en_PP-OCRv3_rec_infer.onnx"),
        rec_keys_path=str(_MODELS / "en_dict.txt"),
    )


def _ocr_page(image: Image.Image) -> list[OcrLine]:
    found, _ = _engine()(np.asarray(image)[:, :, ::-1])  # RGB -> BGR
    lines = []
    for box, text, confidence in found or []:
        xs, ys = [p[0] for p in box], [p[1] for p in box]
        lines.append(OcrLine(text, float(confidence), min(xs), max(xs), min(ys), max(ys)))
    return lines


def layout_text(lines: list[OcrLine]) -> str:
    """Rebuild rows and columns. OCR only returns loose boxes of text.

    Rows of a transaction table become "Date: 02 Nov 2026 | Debit: 18,000.00 | Credit: -".
    Small models cannot tell a debit from a credit by spacing, but the boxes can.
    """
    if not lines:
        return ""
    line_height = float(np.median([line.bottom - line.top for line in lines]))
    char_width = float(
        np.median([(line.right - line.left) / max(len(line.text), 1) for line in lines])
    )

    rows: list[list[OcrLine]] = []
    for line in sorted(lines, key=lambda item: item.middle):
        if rows and line.middle - np.mean([x.middle for x in rows[-1]]) < line_height * 0.6:
            rows[-1].append(line)
        else:
            rows.append([line])

    margin = min(line.left for line in lines)
    header: list[OcrLine] | None = None
    output = []
    for row in rows:
        row.sort(key=lambda item: item.left)
        if _is_table_header(row):
            header = row
        elif header and len(row) >= 3:
            output.append(_labelled_row(row, header))
        else:
            output.append(_spaced_row(row, margin, char_width))
    return "\n".join(output)


def _is_table_header(row: list[OcrLine]) -> bool:
    names = [line.text.lower() for line in row]
    return (
        len(row) >= 4
        and any("date" in name for name in names)
        and any("balance" in name for name in names)
        and not any(char.isdigit() for name in names for char in name)
    )


def _labelled_row(row: list[OcrLine], header: list[OcrLine]) -> str:
    cells: list[list[str]] = [[] for _ in header]
    for line in row:
        # Columns may be left, right or centre aligned, so use whichever edge fits best.
        distances = [
            min(
                abs(line.left - column.left),
                abs(line.right - column.right),
                abs((line.left + line.right) - (column.left + column.right)) / 2,
            )
            for column in header
        ]
        cells[int(np.argmin(distances))].append(line.text)
    return " | ".join(
        f"{column.text}: {' '.join(cell) or '-'}" for column, cell in zip(header, cells)
    )


def _spaced_row(row: list[OcrLine], margin: float, char_width: float) -> str:
    text = ""
    for line in row:
        column = round((line.left - margin) / max(char_width, 1))
        text += " " * max(column - len(text), 2 if text else 0) + line.text
    return text
