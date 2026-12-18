"""Draw synthetic, slightly noisy "scans". Every name and number is invented.

Run from the project root:  python samples/make_samples.py
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).parent

Row = list[tuple[int, str]]  # (x position, text)

PAYSLIP: list[Row] = [
    [(80, "NORTHWIND TEXTILES LTD")],
    [(80, "Payslip for the month of November 2026")],
    [],
    [(80, "Employee Name"), (420, "Asha Verma")],
    [(80, "Employee ID"), (420, "NW-20417")],
    [(80, "Pay Date"), (420, "30 Nov 2026")],
    [],
    [(80, "Earnings"), (420, "Amount"), (640, "Deductions"), (980, "Amount")],
    [(80, "Basic Pay"), (420, "52,000.00"), (640, "Income Tax"), (980, "6,150.00")],
    [(80, "Housing"), (420, "18,500.00"), (640, "Pension"), (980, "4,240.00")],
    [(80, "Transport"), (420, "3,200.00"), (640, "Insurance"), (980, "875.50")],
    [],
    [(80, "Gross Pay"), (420, "73,700.00"), (640, "Total Deductions"), (980, "11,265.50")],
    [],
    [(80, "Net Pay"), (420, "62,434.50")],
]

_COLS = (80, 260, 620, 800, 980)


def _statement(closing: str) -> list[Row]:
    table = [
        ("Date", "Description", "Debit", "Credit", "Balance"),
        ("02 Nov 2026", "Rent transfer", "18,000.00", "", "24,310.75"),
        ("07 Nov 2026", "Grocery store", "2,845.25", "", "21,465.50"),
        ("15 Nov 2026", "Cash deposit", "", "5,000.00", "26,465.50"),
        ("21 Nov 2026", "Electricity bill", "1,932.40", "", "24,533.10"),
        ("30 Nov 2026", "Salary Northwind", "", "62,434.50", "86,967.60"),
    ]
    rows: list[Row] = [
        [(80, "HARBOUR COMMUNITY BANK")],
        [(80, "Statement of Account")],
        [],
        [(80, "Account Holder"), (420, "Asha Verma")],
        [(80, "Account Number"), (420, "004417820936")],
        [(80, "Statement Period"), (420, "01 Nov 2026"), (620, "to"), (680, "30 Nov 2026")],
        [(80, "Opening Balance"), (420, "42,310.75")],
        [],
    ]
    rows += [[(x, cell) for x, cell in zip(_COLS, r) if cell] for r in table]
    return rows + [[], [(80, "Closing Balance"), (420, closing)]]


LETTER: list[Row] = [
    [(80, "Riverside Cycling Club")],
    [],
    [(80, "Dear members,")],
    [(80, "The spring ride starts at the town hall at nine in the morning.")],
    [(80, "Please bring a helmet, water and a spare tube.")],
    [(80, "Lunch will be served at the lake afterwards.")],
]


def draw(rows: list[Row], seed: int = 7) -> Image.Image:
    page = Image.new("L", (1240, 130 + 52 * len(rows)), 255)
    pen = ImageDraw.Draw(page)
    font = ImageFont.load_default(size=26)
    for i, row in enumerate(rows):
        for x, text in row:
            pen.text((x, 60 + 52 * i), text, fill=25, font=font)
    page = page.rotate(0.4, fillcolor=255, resample=Image.Resampling.BICUBIC)
    noise = np.random.default_rng(seed).normal(0, 7, (page.height, page.width))
    return Image.fromarray(np.clip(np.asarray(page) + noise, 0, 255).astype("uint8"))


def main() -> None:
    draw(PAYSLIP).save(OUT / "payslip.png")
    draw(_statement("86,967.60")).convert("RGB").save(OUT / "bank_statement.pdf", resolution=150)
    # Same transactions, but the closing balance was altered: must be flagged.
    draw(_statement("96,967.60")).save(OUT / "bank_statement_tampered.png")
    draw(LETTER).save(OUT / "letter.png")


if __name__ == "__main__":
    main()
