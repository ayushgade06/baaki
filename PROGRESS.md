# Progress

Last updated 23 December 2026.

| Milestone | State | What is left |
|---|---|---|
| M0 Access | **Blocked** | Model terms accepted by the owner, and `HF_TOKEN` attached to the Kaggle notebook |
| M1 Test sets and labels | Done, tag `labels-v1` | A second person to check them. Delhi is not labelled |
| M2 Order reader | Code done | Confirm the parsers on real development readings |
| M3 Decoder | Done and tested | Learn digit confusions from development readings |
| M4 Payslip reader | Code done | Confirm on real development readings |
| M5 Wage engine | Done, 40 of 40 cases with true values | Lawyer's view on the point in `docs/LEGAL.md` |
| M6 App | Done | Publish the real rate database |
| M7 Marathi and languages | Text and Marathi parser written | Fluent speaker; parser has never seen a real reading; official August 2026 order |
| M8 Evaluation | Script done and tested | The GPU run. No results exist |
| M9 User sessions | Not started | Needs real people |
| M10 Deployment | `modal_app.py` written, never run | Owner's approval for an account and its cost |
| M11 Submission | Text and video script written | Results, video, submission |

## Decisions

- The app is plain JavaScript with no build step.
- An unread amount must be answered before continuing. Leaving it blank would count as nothing paid and overstate the gap.
- When a slip's other allowances are as large as the gap, the result says the employer may argue that they count (s. 2(y), second proviso).
- Order PDFs are fetched by script and not stored in the repository.
- `data/baaki.sqlite` is not in the repository until it can be built from real readings.

## Known issues

- Stone-mine pages have no ruled tables, so they get no row reads. They are paid by the piece and never used in a verdict.
- The message layout sent to the model is a guess until the gated example can be opened. The notebook prints that example first.
- Tesseract is not installed here, so that baseline will say "not run" unless it is installed.
