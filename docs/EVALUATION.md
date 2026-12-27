# Evaluation and data

The results are in [RESULTS.md](../RESULTS.md). They come from recorded readings in `results/raw/`, so anyone can rebuild them without a GPU.

**How the test was kept fair.** The parsers were adjusted on development pages only: 62 of 104 development rates were right with the first version and 102 at the freeze. The code was then tagged `frozen-v1` and the test pages were scored once. After that, only the wording of the tables and the simpler methods they are compared with have changed. No reading rule has.

**What the checks did.** On the central test pages Patram's readings had no wrong rate even without the checks, and the checks refused two rates that were right. Their value shows in the break-a-digit test below, not in these pages.

**The second run.** The plain prompt, the damaged copies and the smaller models were read after the test was scored, on the same pages and with the same reading rules. In these too, no rate was wrong with or without the checks: on a bad copy Patram leaves rows out rather than misreading them.

**A change to the comparison.** The simpler methods first got credit only for a sum written out as `637 + 387 = 1024`. A plain Patram request often puts the three numbers in neighbouring table cells instead, so they now count too, for every method. That raised the plain request from 96 to 156, the hidden PDF text from 110 to 135 and Tesseract from 74 to 87. Baaki's own score did not change.

## Test data

| Set | Size | Split |
|---|---|---|
| Central orders | 260 printed rates on 45 pages (104 development, 156 test) | October 2025 order for development; April 2026 and October 2026 for test |
| Maharashtra order, Marathi | 265 printed rates | Pages 4 and 5 for development, 6 to 8 for test. Same order on both sides, so this split is weaker |
| Payslips | 60 made-up slips in 6 layouts | 20 development, 40 test |
| Photo to verdict | 40 cases: 18 short, 12 fine, 10 cannot tell | All test |
| CORD-v2 | First 100 test receipts, CC BY 4.0 | Public benchmark |

## What to know before trusting it

- An AI assistant typed the labels from the page images before any model run. Every labelled sum adds up, but no second person has checked them.
- The payslips are made up. Half of the test slips imitate a phone photo in software. None is a real print photographed by hand.
- The damaged order copies are simulated too.
- The simpler methods are scored kindly: they only need the right three numbers together somewhere on the page.
- Misses count. A row the model skips is reported as refused, not left out.

## Break-a-digit test

This tests Baaki's checks, not Patram's reading. It starts from the 104 hand-labelled rates of the October 2026 order and makes every possible one-digit mistake in each, 8,418 in all.

| Evidence the checker may use | Put right | Refused | Wrong number used |
|---|---:|---:|---:|
| The printed sum alone | 0 | 8,418 | 0 |
| The same rate printed elsewhere in the order | 8,370 | 48 | 0 |

The result is the same without the second look at the row. Two limits: the other printings are taken as read correctly, and two mistakes that happen to cancel out in the same sum are not covered.

Run it with `uv run python tools/break_test.py`. It takes a minute or two on a CPU.

## Producing the results

1. Accept the terms at [the model page](https://huggingface.co/bharatgenai/Patram1.5-7B).
2. Open the Kaggle notebook `notebooks/baaki-patram.ipynb`, attach the secret `HF_TOKEN`, choose the T4 x2 accelerator, and run all.
3. Copy its `readings-*.jsonl` and `bench-*.json` into `results/raw/`.
4. Then, on any computer (the freeze has already happened, so this only rebuilds the tables):

```sh
uv run python evaluate.py --split dev      # adjust parsers on development pages only
uv run python evaluate.py --fit            # learn digit confusions from development pages
git tag frozen-v1                          # nothing changes after this
uv run python -c "from baaki import pipeline as p; print(p.publish(), p.write_crops())"
uv run python evaluate.py --split test --write
```
