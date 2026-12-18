"""Pydantic models: what a document must look like before anything else may use it.

The model is asked to copy values exactly as printed. Turning "1,234.50" into a
number and "30 Nov 2026" into a date is done here, in code that can be tested.
"""

import re
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, Field, WithJsonSchema, model_validator

# 1,234.50 and 12,34,567.00 are fine. 1.234.50 (a misread comma) is rejected, not guessed.
_AMOUNT = re.compile(r"(?:\d{1,3}(?:,\d{2,3})*,\d{3}|\d+)(?:\.\d{1,2})?")
_DATE_FORMATS = ("%d%b%Y", "%d%B%Y", "%b%d%Y", "%B%d%Y", "%Y%m%d")


def parse_money(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    text = value.strip()
    negative = text.startswith(("(", "-")) or text.upper().endswith("DR")
    number = re.sub(r"^[^\d]+|[^\d]+$", "", text)
    if not _AMOUNT.fullmatch(number):
        raise ValueError(f"not an amount: {value!r}")
    amount = Decimal(number.replace(",", ""))
    return -amount if negative else amount


def parse_optional_money(value: Any) -> Any:
    if isinstance(value, str) and value.strip().lower() in {"", "-", "null", "none", "n/a"}:
        return None
    return parse_money(value)


def parse_date(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    # All-number dates such as 03/04/2026 can mean two different days, so only
    # named months and year-first dates are accepted.
    if re.fullmatch(r"\s*\d{1,2}\D\d{1,2}\D\d{2,4}\s*", value):
        raise ValueError(f"ambiguous date: {value!r}")
    compact = re.sub(r"[^0-9A-Za-z]", "", value)
    for pattern in _DATE_FORMATS:
        try:
            return datetime.strptime(compact, pattern).date()
        except ValueError:
            continue
    raise ValueError(f"not a date: {value!r}")


# In the JSON schema these are strings, so the model copies instead of converting.
_STRING = WithJsonSchema({"type": "string"}, mode="validation")
_STRING_OR_NULL = WithJsonSchema({"type": ["string", "null"]}, mode="validation")

Money = Annotated[Decimal, BeforeValidator(parse_money), _STRING]
OptionalMoney = Annotated[Decimal | None, BeforeValidator(parse_optional_money), _STRING_OR_NULL]
DocDate = Annotated[date, BeforeValidator(parse_date), _STRING]
Text = Annotated[str, Field(min_length=1, max_length=200)]


class DocumentType(StrEnum):
    PAYSLIP = "payslip"
    BANK_STATEMENT = "bank_statement"
    OTHER = "other"


class Payslip(BaseModel):
    document_type: Literal[DocumentType.PAYSLIP] = DocumentType.PAYSLIP
    employer_name: Text
    employee_name: Text
    pay_date: DocDate
    gross_pay: Money
    total_deductions: Money
    net_pay: Money


class Transaction(BaseModel):
    date: DocDate
    description: Text
    debit: OptionalMoney
    credit: OptionalMoney
    balance: Money

    @model_validator(mode="after")
    def one_direction(self) -> "Transaction":
        if (self.debit is None) == (self.credit is None):
            raise ValueError("exactly one of debit and credit must be filled in")
        return self


class BankStatement(BaseModel):
    document_type: Literal[DocumentType.BANK_STATEMENT] = DocumentType.BANK_STATEMENT
    bank_name: Text
    account_holder: Text
    account_number: Text
    period_start: DocDate
    period_end: DocDate
    opening_balance: Money
    closing_balance: Money
    transactions: list[Transaction]


ExtractedData = Annotated[Payslip | BankStatement, Field(discriminator="document_type")]


class Status(StrEnum):
    ACCEPTED = "accepted"  # every check passed
    NEEDS_REVIEW = "needs_review"  # a person must look, see `issues`
    UNSUPPORTED = "unsupported"  # neither a payslip nor a bank statement


class Issue(BaseModel):
    code: Literal[
        "extraction_failed", "totals_mismatch", "not_in_document", "bad_period", "low_ocr_confidence"
    ]
    message: str


class IntakeResult(BaseModel):
    status: Status
    document_type: DocumentType
    data: ExtractedData | None = None
    issues: list[Issue] = []
    pages: int
    ocr_confidence: float = Field(ge=0, le=1, description="Lowest confidence of any line")
