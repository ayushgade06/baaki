# Baaki (बाकी)

Photograph a payslip. See what it still owes you, with the government order that proves it.

*Baaki* means "the balance still due". It reads two documents with [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B): a worker's wage slip, and the government's scanned minimum wage order. Plain Python then works out the gap and marks the exact line in the order.

Built for the Patram Innovision Hackathon by BharatGen, Track 4.

## Results

Scored once, after the code was frozen (tag `frozen-v1`). Every table is in [RESULTS.md](RESULTS.md).

| Test | Right | Wrong but used | Refused |
|---|---:|---:|---:|
| 156 printed rates, two central orders | 147 | 0 | 9 |
| 320 payslip fields, 40 made-up slips | 273 | 0 | 47 |
| 151 rates, Marathi order | 0 | 0 | 151 |

The October order prints its rates in English and again in Hindi, so a row missed in one place is covered by the other. All 104 different rates the app answers with from these two orders are right.

From photo to verdict with nobody correcting the reading, 23 of 40 cases came out fully right and none claimed more than was owed. Marathi tables are too dense for the model today, and Baaki refuses all of them.

Compressed to 8-bit, Patram read as many rates right in one pass as at full size (149 of 156), on one T4 instead of two. That halves the cost of a page. No damaged copy or smaller model gave a wrong rate; they lost rows instead. [RESULTS.md](RESULTS.md) has every table.

## The idea

Wage orders are scanned tables, and a model can misread one digit in them without any sign that it did. But each rate is printed as a sum, `637 + 387 = 1024`, and the same allowance and rate are printed again elsewhere in the order. Baaki uses that redundancy:

| Status | Meaning |
|---|---|
| Proven | The printed sum adds up as read |
| Repaired | The sum was broken, other parts of the order left one clear correction, and a second look at the row agreed |
| Refused | Nothing settles it, so the number is never used |

A broken sum alone never justifies a repair, because it can usually be fixed in dozens of ways. Try it on the "Break a digit" page, which runs the same decoder and needs no GPU.

The model never decides the verdict. `baaki/engine.py` does, and it answers "we cannot tell" when a fact is missing.

## Run it

You need [uv](https://docs.astral.sh/uv/).

```sh
uv sync
uv run python tools/get_orders.py   # the wage orders, about 20 MB
uv run uvicorn baaki.app:app --port 8000
uv run pytest -n 2
```

New photos need a GPU with about 16 GB for the weights. See [.env.example](.env.example) for the settings. Without one, samples replay recorded Patram readings, typed values work, and the app says that new photos cannot be read.

## Limits

- Verdicts cover central-government workplaces from October 2025. Central orders are the only ones loaded for verdicts; Maharashtra and Delhi orders are used to test reading.
- Piece-rate work and tax, PF and ESI are not checked.
- The Hindi and Marathi text was checked by a fluent speaker, the project's author.
- This reads public documents. It is not legal advice.

## Privacy

A slip is held in memory for at most 15 minutes. It is never written to disk or logged. Names, bank numbers and other identity fields are dropped before anything reaches the browser. All sample slips are made up.

## More

[Architecture and API](docs/ARCHITECTURE.md) | [Evaluation and data](docs/EVALUATION.md) | [Legal basis](docs/LEGAL.md) | [Submission pack](docs/SUBMISSION.md) | [Progress](PROGRESS.md)
