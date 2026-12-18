from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

SAMPLES = Path(__file__).parent.parent / "samples"


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def upload(client):
    """Send a sample by name, or raw bytes."""

    def send(source: str | bytes):
        content = source if isinstance(source, bytes) else (SAMPLES / source).read_bytes()
        return client.post("/documents/extract", files={"file": ("upload", content)})

    return send


@pytest.fixture
def statement():
    """What a perfect model would return for samples/bank_statement.pdf."""
    rows = [
        ("02 Nov 2026", "Rent transfer", "18,000.00", None, "24,310.75"),
        ("07 Nov 2026", "Grocery store", "2,845.25", None, "21,465.50"),
        ("15 Nov 2026", "Cash deposit", None, "5,000.00", "26,465.50"),
        ("21 Nov 2026", "Electricity bill", "1,932.40", None, "24,533.10"),
        ("30 Nov 2026", "Salary Northwind", None, "62,434.50", "86,967.60"),
    ]
    keys = ("date", "description", "debit", "credit", "balance")
    return {
        "document_type": "bank_statement",
        "bank_name": "Harbour Community Bank",
        "account_holder": "Asha Verma",
        "account_number": "004417820936",
        "period_start": "01 Nov 2026",
        "period_end": "30 Nov 2026",
        "opening_balance": "42,310.75",
        "closing_balance": "86,967.60",
        "transactions": [dict(zip(keys, row)) for row in rows],
    }


@pytest.fixture
def fake_model(monkeypatch):
    """Replace the model with scripted answers. OCR and everything else stay real."""

    def script(*answers):
        import json

        queue = [a if isinstance(a, str) else json.dumps(a) for a in answers]
        calls = []

        def chat(messages, schema):
            calls.append(list(messages))
            return queue.pop(0)

        monkeypatch.setattr("app.extract._chat", chat)
        return calls

    return script
