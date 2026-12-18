from datetime import date
from decimal import Decimal

import pytest

from app.schemas import Transaction, parse_date, parse_money


@pytest.mark.parametrize(
    ("printed", "expected"),
    [
        ("1,234.50", "1234.50"),
        ("12,34,567.00", "1234567.00"),
        ("$ 75", "75"),
        ("Rs. 1,500.00", "1500.00"),
        ("(40.00)", "-40.00"),
        ("40.00 DR", "-40.00"),
        ("40.00 CR", "40.00"),
    ],
)
def test_money_is_parsed(printed, expected):
    assert parse_money(printed) == Decimal(expected)


@pytest.mark.parametrize("printed", ["1.234.50", "1,23", "12O.00", "", "abc", "1.234,50"])
def test_unclear_money_is_rejected(printed):
    with pytest.raises(ValueError):
        parse_money(printed)


@pytest.mark.parametrize(
    "printed", ["30 Nov 2026", "30NoV2026", "30-November-2026", "Nov 30, 2026", "2026-11-30"]
)
def test_dates_are_parsed(printed):
    assert parse_date(printed) == date(2026, 11, 30)


@pytest.mark.parametrize("printed", ["03/04/2026", "3-4-26", "31 Feb 2026", "soon"])
def test_unclear_dates_are_rejected(printed):
    with pytest.raises(ValueError):
        parse_date(printed)


@pytest.mark.parametrize(("debit", "credit"), [("5.00", "5.00"), (None, None), ("", "-")])
def test_transaction_needs_exactly_one_direction(debit, credit):
    with pytest.raises(ValueError, match="exactly one"):
        Transaction(
            date="01 Nov 2026", description="x", debit=debit, credit=credit, balance="1.00"
        )
