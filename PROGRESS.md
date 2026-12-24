# Progress

Last updated 24 December 2026.

| Milestone | State | What is left |
|---|---|---|
| M0 Access | Done 24 December. Patram loads and reads on two T4 GPUs | - |
| M1 Test sets and labels | Done, tag `labels-v1` | A second person to check them. Delhi is not labelled |
| M2 Order reader | Code done | Confirm the parsers on real development readings |
| M3 Decoder | Done and tested | Learn digit confusions from development readings |
| M4 Payslip reader | Code done, adjusted after the first real reading (the JSON read drops other allowances, the Markdown read keeps them) | Confirm on the other development slips |
| M5 Wage engine | Done, 40 of 40 cases with true values | Lawyer's view on the point in `docs/LEGAL.md` |
| M6 App | Done | Publish the real rate database |
| M7 Marathi and languages | Text checked by a fluent speaker, the author. Marathi parser written | The parser has never seen a real reading; official August 2026 order |
| M8 Evaluation | Script done and tested. Full GPU run started 24 December | Results, once it finishes |
| M9 User sessions | Not started | Needs real people |
| M10 Deployment | Site live at https://ayushgade23--baaki-web.us-east.modal.run without a GPU: samples and typed values only | Redeploy with the real rate database. Live photo reading is written but not deployed: Modal needs a payment card for the GPU |
| M11 Submission | Text and video script written | Results, video, submission |

## Decisions

- The app is plain JavaScript with no build step.
- An unread amount must be answered before continuing. Leaving it blank would count as nothing paid and overstate the gap.
- When a slip's other allowances are as large as the gap, the result says the employer may argue that they count (s. 2(y), second proviso).
- Order PDFs are fetched by script and not stored in the repository.
- `data/baaki.sqlite` is not in the repository until it can be built from real readings.

## Known issues

- Stone-mine pages have no ruled tables, so they get no row reads. They are paid by the piece and never used in a verdict.
- Tesseract is not installed here, so that baseline will say "not run" unless it is installed.
