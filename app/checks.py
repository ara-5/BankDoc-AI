"""Step 3: does the extracted data agree with itself and with the page?

Nothing here corrects a value. A mismatch becomes an issue for a person to settle.
"""

import re
from decimal import Decimal

from app.config import settings
from app.ocr import OcrResult
from app.schemas import BankStatement, Issue, Payslip, parse_money


def run_checks(data: Payslip | BankStatement, ocr: OcrResult) -> list[Issue]:
    specific = _check_payslip(data) if isinstance(data, Payslip) else _check_statement(data)
    return specific + _check_grounding(data, ocr.text) + _check_confidence(ocr)


def _check_payslip(slip: Payslip) -> list[Issue]:
    issues = []
    expected = slip.gross_pay - slip.total_deductions
    if expected != slip.net_pay:
        issues.append(
            _mismatch(f"Gross minus deductions is {expected}, but net pay is {slip.net_pay}.")
        )
    if _squash(slip.employer_name) == _squash(slip.employee_name):
        issues.append(
            Issue(
                code="extraction_failed",
                message="Employer and employee have the same name, so one was misread.",
            )
        )
    return issues


def _check_statement(statement: BankStatement) -> list[Issue]:
    issues = []
    if statement.period_start > statement.period_end:
        issues.append(Issue(code="bad_period", message="The period ends before it starts."))

    previous = statement.opening_balance
    for number, row in enumerate(statement.transactions, start=1):
        if not statement.period_start <= row.date <= statement.period_end:
            issues.append(
                Issue(
                    code="bad_period",
                    message=f"Row {number} is dated {row.date}, outside the statement period.",
                )
            )
        expected = previous + (row.credit or 0) - (row.debit or 0)
        if expected != row.balance:
            issues.append(
                _mismatch(f"Row {number} should leave {expected}, but shows {row.balance}.")
            )
        previous = row.balance  # carry on from the page, so one bad row gives one issue

    if previous != statement.closing_balance:
        issues.append(
            _mismatch(
                f"The last balance is {previous}, but the closing balance is "
                f"{statement.closing_balance}."
            )
        )
    return issues


def _check_grounding(data: Payslip | BankStatement, text: str) -> list[Issue]:
    """Catch made-up values: each amount and name must be somewhere in the OCR text."""
    printed_amounts = set()
    for token in re.findall(r"\d[\d,.]*\d|\d", text):
        try:
            printed_amounts.add(parse_money(token))
        except ValueError:
            continue
    printed_text = _squash(text)

    issues = []
    for name, value in _leaves(data.model_dump(exclude={"document_type"})):
        if isinstance(value, Decimal):
            found = abs(value) in printed_amounts
        elif isinstance(value, str):
            found = _squash(value) in printed_text
        else:
            continue  # dates are reformatted on parsing; the period check covers them
        if not found:
            issues.append(
                Issue(code="not_in_document", message=f"{name} ({value}) is not on the page.")
            )
    return issues


def _check_confidence(ocr: OcrResult) -> list[Issue]:
    weak = [line.text for line in ocr.lines if line.confidence < settings.min_ocr_confidence]
    if not weak:
        return []
    return [Issue(code="low_ocr_confidence", message=f"Hard to read: {', '.join(weak[:5])}")]


def _leaves(value, name: str = ""):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from _leaves(item, f"{name}.{key}" if name else key)
    elif isinstance(value, list):
        for index, item in enumerate(value, start=1):
            yield from _leaves(item, f"{name}[{index}]")
    else:
        yield name, value


def _squash(text: str) -> str:
    return re.sub(r"[\W_]", "", text).casefold()


def _mismatch(message: str) -> Issue:
    return Issue(code="totals_mismatch", message=message)
