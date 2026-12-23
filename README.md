# BankDoc AI

Send a scanned payslip or bank statement, get back validated JSON. Everything runs on your own machine: no document is sent to a cloud service.

BankDoc AI is the document reader behind [AraSure](https://github.com/ara-5/banking-agent), a loan pre-screening agent that uses its output to check an application and then hands the decision to a loan officer.

```
file -> OCR -> classify -> extract -> check -> accepted | needs_review | unsupported
```

| Step | File | What it does |
|---|---|---|
| OCR | [app/ocr.py](app/ocr.py) | Reads PDF, PNG or JPEG with RapidOCR and PaddleOCR's English recogniser ([models/](models/README.md)), which keeps the spaces between words, and rebuilds the rows and columns |
| Document AI | [app/extract.py](app/extract.py) | A local model (Ollama) names the document type, then fills in its fields |
| Pydantic | [app/schemas.py](app/schemas.py) | Turns printed text into real amounts and dates, and rejects anything unclear |
| Checks | [app/checks.py](app/checks.py) | Confirms that the sums add up and that every amount and name is on the page |
| FastAPI | [app/main.py](app/main.py) | `POST /documents/extract` and `GET /health` |

## Run it

You need [uv](https://docs.astral.sh/uv/) and [Ollama](https://ollama.com/).

```
ollama pull llama3.2:3b
uv sync
uv run uvicorn app.main:app
```

Open http://127.0.0.1:8000/docs and upload a file from `samples/`, or use curl:

```
curl -F "file=@samples/bank_statement_tampered.png" http://127.0.0.1:8000/documents/extract
```

That sample has an altered closing balance, so the answer includes:

```json
{
  "status": "needs_review",
  "document_type": "bank_statement",
  "issues": [
    {
      "code": "totals_mismatch",
      "message": "The last balance is 86967.60, but the closing balance is 96967.60."
    }
  ]
}
```

## Design choices

- **Code reads the columns, not the model.** A small model cannot tell a debit from a credit by spacing. The OCR boxes show which heading each amount sits under, so table rows reach the model already labelled: `Date: 02 Nov 2026 | Debit: 18,000.00 | Credit: -`.
- **The model copies, code converts.** The model returns `"1,234.50"` as printed. Python turns it into a `Decimal`, so there are no rounding errors.
- **Unclear values are rejected, not guessed.** `1.234.50` is not an amount, and `03/04/2026` could be two different days.
- **Failed sums never go back to the model.** Format errors get one retry. If a model is told that the totals are wrong, it can invent numbers that fit, so a person looks at those instead.

## Limits

- `accepted` means that the checks passed. It does not prove that the document is genuine, or that every field is right. Use it to sort work, not to approve a loan.
- It knows two document types, in English, up to 5 pages and 12,000 characters.
- All-number dates such as `30/11/2026` go to review.
- The API has no login. Keep it on your own machine until you add one.
- All samples are synthetic. Do not commit real customer documents.

## Tests

```
uv run pytest            # real OCR, scripted model
uv run pytest -m live    # real OCR and real model, needs Ollama
```

Settings such as the model are in [app/config.py](app/config.py). Change them with environment variables, for example `INTAKE_MODEL=llama3.1:8b`.

## Next: a LangGraph agent

Each step is already a plain function, so it can become a graph node:

| Here | In the graph |
|---|---|
| `IntakeResult` | Part of the graph state |
| `read_document`, `classify`, `extract`, `run_checks` | Nodes |
| `status` | The conditional edge after the checks |
| `needs_review` | `interrupt()`, so a person can decide |

## License

[MIT](LICENSE)
