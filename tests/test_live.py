"""Real OCR and real model. Run with: pytest -m live"""

import pytest

pytestmark = pytest.mark.live


@pytest.mark.parametrize(
    ("sample", "kind", "status"),
    [
        ("payslip.png", "payslip", "accepted"),
        ("bank_statement.pdf", "bank_statement", "accepted"),
        ("bank_statement_tampered.png", "bank_statement", "needs_review"),
        ("letter.png", "other", "unsupported"),
    ],
)
def test_samples(upload, sample, kind, status):
    body = upload(sample).json()
    assert (body["document_type"], body["status"]) == (kind, status), body["issues"]
