# Progress

Last updated 26 December 2026.

| Milestone | State | What is left |
|---|---|---|
| M0 Access | Done 24 December. Patram loads and reads on two T4 GPUs | - |
| M1 Test sets and labels | Done, tag `labels-v1` | A second person to check them. Delhi is not labelled |
| M2 Order reader | Done: 147 of 156 central test rates right, 0 wrong | - |
| M3 Decoder | Done and tested, digit confusions learned from development readings | - |
| M4 Payslip reader | Done: 273 of 320 test fields right, 0 wrong | - |
| M5 Wage engine | Done, 40 of 40 cases with true values | Lawyer's view on the point in `docs/LEGAL.md` |
| M6 App | Done, with the real rate database: all 156 rates proven | - |
| M7 Marathi and languages | Text checked by a fluent speaker. The Marathi order is refused in full: the model misreads its dense tables | Official August 2026 order |
| M8 Evaluation | Scored once after tag `frozen-v1` | Plain-prompt, damaged-copy and smaller-model comparisons need a second GPU run |
| M9 User sessions | Not started | Needs real people |
| M10 Deployment | Site live at https://ayushgade23--baaki-web.us-east.modal.run without a GPU: samples and typed values only | Redeploy with the real rate database. Live photo reading is written but not deployed: Modal needs a payment card for the GPU |
| M11 Submission | Results in the write-up | Video, submission |

## Decisions

- The app is plain JavaScript with no build step.
- An unread amount must be answered before continuing. Leaving it blank would count as nothing paid and overstate the gap.
- When a slip's other allowances are as large as the gap, the result says the employer may argue that they count (s. 2(y), second proviso).
- Order PDFs are fetched by script and not stored in the repository.
- `data/baaki.sqlite` is built from the real readings in `results/raw/`.

## Known issues

- Stone-mine pages have no ruled tables, so they get no row reads. They are paid by the piece and never used in a verdict.
