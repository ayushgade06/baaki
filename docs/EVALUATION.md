# Evaluation and data

**There are no accuracy results yet.** The first full Patram run is in progress, so `RESULTS.md` does not exist yet and the app says so on its Accuracy page.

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
- The three simpler methods are scored kindly: they only need the right sum somewhere on the page.
- Misses count. A row the model skips is reported as refused, not left out.

## Producing the results

1. Accept the terms at [the model page](https://huggingface.co/bharatgenai/Patram1.5-7B).
2. Open the Kaggle notebook `notebooks/baaki-patram.ipynb`, attach the secret `HF_TOKEN`, choose the T4 x2 accelerator, and run all.
3. Copy its `readings-*.jsonl` and `bench-*.json` into `results/raw/`.
4. Then, on any computer:

```sh
uv run python evaluate.py --split dev      # adjust parsers on development pages only
uv run python evaluate.py --fit            # learn digit confusions from development pages
git tag frozen-v1                          # nothing changes after this
uv run python -c "from baaki import pipeline as p; print(p.publish(), p.write_crops())"
uv run python evaluate.py --split test --write
```
