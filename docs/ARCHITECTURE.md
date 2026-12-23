# Architecture

```mermaid
flowchart LR
  subgraph once[Once per order]
    A[Scanned order] --> B[Straighten page, find ruled rows]
    B --> C[Patram reads the page]
    B --> D[Patram reads each row twice]
    C --> E[Decoder: prove, repair or refuse]
    D --> E
    E --> F[(SQLite rates and row positions)]
  end
  subgraph check[Each check]
    G[Payslip photo] --> H[Patram reads it as JSON and as a table]
    H --> I[Compare the two, check the slip's sums]
    I --> J[Person confirms and answers up to four questions]
    J --> K[Wage engine]
    F --> K
    K --> L[Verdict, marked line in the order, letter]
  end
```

| File | Job |
|---|---|
| `baaki/patram.py` | The only place that talks to the model: recorded, vLLM or local |
| `baaki/orders.py` | Page straightening, table and row finding, parsing |
| `baaki/decoder.py` | Proves, repairs or refuses each printed sum. Standard library only |
| `baaki/pipeline.py` | Joins the reads, publishes the database, positions the highlight |
| `baaki/payslip.py` | Photo quality checks, two reads, identity removal |
| `baaki/engine.py` | The law as code. Exact decimals, rounds down |
| `baaki/app.py` | HTTP and page |
| `evaluate.py` | Every reported number |

## When a digit is repaired

1. The sum as read does not add up.
2. Another fact in the order (the separate allowance table, the industry's common allowance, or the same rate printed elsewhere) fits exactly one likely correction.
3. A second, larger read of that row shows the corrected number.

If any step fails, the rate is refused and the app says so.

## HTTP

| Route | Does |
|---|---|
| `POST /api/payslip` | Upload a JPG, PNG or PDF (10 MB, 3 pages). Returns `202 {job_id}` |
| `POST /api/order-page` | Same, for one page of a wage order |
| `GET /api/jobs/{id}` | `reading`, `done` with the fields or rows, or `error` |
| `GET /api/options?period=` | Work types, levels and cities in the order for that month |
| `POST /api/check` | Values and answers in, verdict and every step of the sum out |
| `GET /api/rates/{id}/table`, `/crop` | The picture of the printed table or line |
| `GET`, `POST /api/break` | Rates to play with; runs the decoder on a changed digit |
| `POST /api/letter` | The letter as HTML, only when the verdict is short |
| `GET /healthz` | Whether the database and the model are ready |

Errors look like `{"error": {"code": "TOO_BLURRED", "message": "..."}}`.

## Safety

- Upload type is checked from the bytes, not the name. Size, page count and uploads per hour are limited.
- Slip text is only ever parsed into numbers and short fields, so instructions written on a document have nothing to act on.
- The page sets a content security policy and cannot be framed.
- The upload limit is kept in memory per address. Behind a shared proxy, everyone would share one limit.

## Deploying

`modal_app.py` runs the app and the model on one L4. It has not been deployed or tested yet. Without a GPU, any host that runs Python can serve the replay mode with the command in the README.
