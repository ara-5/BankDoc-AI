"""Real OCR on the sample documents. No model needed."""

import pytest

from app.ocr import read_document
from tests.conftest import SAMPLES


@pytest.mark.parametrize(
    ("sample", "expected"),
    [
        ("payslip.png", ["NORTHWIND TEXTILES LTD", "Net Pay", "Total Deductions", "30 Nov 2026"]),
        ("bank_statement.pdf", ["HARBOUR COMMUNITY BANK", "Statement of Account", "Asha Verma"]),
        ("bank_statement_tampered.png", ["Grocery store", "Statement Period", "02 Nov 2026"]),
    ],
)
def test_words_keep_their_spaces(sample, expected):
    # RapidOCR's default recogniser returned "NORTHWINDTEXTILESLTD" and "30NoV2026".
    text = read_document((SAMPLES / sample).read_bytes()).text
    for phrase in expected:
        assert phrase in text


def test_amounts_are_read_unchanged():
    text = read_document((SAMPLES / "payslip.png").read_bytes()).text
    for amount in ["52,000.00", "73,700.00", "11,265.50", "62,434.50"]:
        assert amount in text
