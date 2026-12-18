from app.ocr import OcrLine, layout_text


def cell(text, left, right, row):
    return OcrLine(text, 0.99, left, right, row * 40, row * 40 + 20)


def test_amounts_get_the_heading_of_their_column():
    lines = [
        cell("Date", 0, 40, 0),
        cell("Details", 200, 270, 0),
        cell("Debit", 450, 500, 0),
        cell("Credit", 640, 700, 0),
        cell("Balance", 830, 900, 0),
        cell("01 Nov 2026", 0, 110, 1),
        cell("Deposit", 200, 270, 1),
        cell("12,345,678.00", 570, 700, 1),  # right aligned and wider than its heading
        cell("900.00", 840, 900, 1),
    ]
    assert layout_text(lines) == (
        "Date: 01 Nov 2026 | Details: Deposit | Debit: - | Credit: 12,345,678.00 | Balance: 900.00"
    )


def test_text_outside_a_table_keeps_its_spacing():
    text = layout_text([cell("40.00", 200, 250, 0), cell("Tax", 0, 30, 0)])
    assert text.startswith("Tax   ") and text.endswith("40.00")


def test_empty_page():
    assert layout_text([]) == ""
