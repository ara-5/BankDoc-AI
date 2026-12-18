"""The full service with real OCR. Only the language model is scripted."""

import httpx
import pytest

from app.config import settings

STATEMENT = {"document_type": "bank_statement"}


def codes(body):
    return [issue["code"] for issue in body["issues"]]


def test_good_statement_is_accepted(upload, fake_model, statement):
    fake_model(STATEMENT, statement)
    body = upload("bank_statement.pdf").json()
    assert (body["status"], body["issues"]) == ("accepted", [])
    assert body["data"]["closing_balance"] == "86967.60"
    assert body["data"]["transactions"][0]["date"] == "2026-11-02"


def test_altered_closing_balance_is_flagged(upload, fake_model, statement):
    fake_model(STATEMENT, statement | {"closing_balance": "96,967.60"})
    body = upload("bank_statement_tampered.png").json()
    assert body["status"] == "needs_review"
    assert codes(body) == ["totals_mismatch"]


def test_credit_read_as_debit_is_flagged(upload, fake_model, statement):
    row = statement["transactions"][2]
    row["debit"], row["credit"] = row["credit"], row["debit"]
    fake_model(STATEMENT, statement)
    body = upload("bank_statement.pdf").json()
    assert body["status"] == "needs_review"
    assert codes(body) == ["totals_mismatch"]


def test_invented_values_are_flagged_even_if_the_sums_work(upload, fake_model):
    fake_model(
        {"document_type": "payslip"},
        {
            "employer_name": "Made Up Ltd",
            "employee_name": "Asha Verma",
            "pay_date": "30 Nov 2026",
            "gross_pay": "100.00",
            "total_deductions": "40.00",
            "net_pay": "60.00",
        },
    )
    body = upload("payslip.png").json()
    assert body["status"] == "needs_review"
    assert codes(body) == ["not_in_document"] * 4


def test_format_error_gets_one_retry(upload, fake_model, statement):
    calls = fake_model(STATEMENT, statement | {"opening_balance": "unknown"}, statement)
    assert upload("bank_statement.pdf").json()["status"] == "accepted"
    assert "opening_balance" in calls[-1][-1]["content"]


def test_second_format_error_goes_to_review(upload, fake_model):
    fake_model(STATEMENT, "{}", "{}")
    body = upload("bank_statement.pdf").json()
    assert (body["status"], body["data"]) == ("needs_review", None)
    assert codes(body) == ["extraction_failed"]


def test_failed_sums_are_never_sent_back_to_the_model(upload, fake_model, statement):
    calls = fake_model(STATEMENT, statement | {"closing_balance": "96,967.60"})
    upload("bank_statement_tampered.png")
    assert len(calls) == 2  # classify and extract, no retry


def test_other_documents_are_unsupported(upload, fake_model):
    fake_model({"document_type": "other"})
    body = upload("letter.png").json()
    assert (body["status"], body["data"]) == ("unsupported", None)


@pytest.mark.parametrize(
    ("content", "status"),
    [
        (b"", 415),
        (b"MZ not a document", 415),
        (b"%PDF-1.7 broken", 422),
        (b"\x89PNG\r\n\x1a\nbroken", 422),
    ],
)
def test_bad_files_are_refused(upload, content, status):
    assert upload(content).status_code == status


def test_oversized_file_is_refused(upload, monkeypatch):
    monkeypatch.setattr(settings, "max_upload_bytes", 1000)
    assert upload("payslip.png").status_code == 413


def test_ollama_down_gives_503(upload, monkeypatch):
    def refuse(*args, **kwargs):
        raise httpx.ConnectError("refused")

    monkeypatch.setattr("app.extract.httpx.post", refuse)
    assert upload("payslip.png").status_code == 503
