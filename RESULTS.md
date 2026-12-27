# Results

Split: test. Model: bharatgenai/Patram1.5-7B. Rebuild with `uv run python evaluate.py --split test --write`.

156 printed rates in central orders: 147 right, 0 wrong, 9 refused.

## Printed rates, by order

|  | Cells | Right | Wrong | Refused | Wrong among used | 95% interval | Cells used |
|---|---|---|---|---|---|---|---|
| October 2026 order | 104 | 95 | 0 | 9 | 0.0% | 0% to 3.2% (rule of three) | 91.3% |
| April 2026 order | 52 | 52 | 0 | 0 | 0.0% | 0% to 5.8% (rule of three) | 100.0% |
| Maharashtra order, Marathi | 151 | 0 | 0 | 151 | 0.0% | 0.0% to 0.0% | 0.0% |

Refused includes rows the reading missed. Refused rates are never used in a verdict.

## Rates the app answers with

|  | Different rates | Right | Wrong | No answer |
|---|---|---|---|---|
| October 2026 order | 52 | 52 | 0 | 0 |
| April 2026 order | 52 | 52 | 0 | 0 |

The October 2026 order prints its rates in English and again in Hindi, so a row missed in one place is covered by the other.

## What each check adds, central orders

|  | Cells | Right | Wrong | Refused | Wrong among used | 95% interval | Cells used |
|---|---|---|---|---|---|---|---|
| As read, no checks | 156 | 149 | 0 | 7 | 0.0% | 0% to 2.0% (rule of three) | 95.5% |
| Keep only sums that add up | 156 | 147 | 0 | 9 | 0.0% | 0% to 2.0% (rule of three) | 94.2% |
| Plus allowance table and industry group | 156 | 147 | 0 | 9 | 0.0% | 0% to 2.0% (rule of three) | 94.2% |
| Plus the rate printed elsewhere (full) | 156 | 147 | 0 | 9 | 0.0% | 0% to 2.0% (rule of three) | 94.2% |



## Against simpler ways to read the order

|  | Printed sums | Found | Not on the page | Found, share |
|---|---|---|---|---|
| Text already inside the PDF, October 2026 order | 104 | 99 | 0 | 95.2% |
| Tesseract, English, October 2026 order | 104 | 38 | 2 | 36.5% |
| Tesseract, Hindi and English, October 2026 order | 104 | 13 | 18 | 12.5% |
| Patram, plain request, October 2026 order | 104 | 104 | 0 | 100.0% |
| Baaki, October 2026 order | 104 | 95 | 0 | 91.3% |
| Text already inside the PDF, April 2026 order | 52 | 36 | 1 | 69.2% |
| Tesseract, English, April 2026 order | 52 | 49 | 1 | 94.2% |
| Tesseract, Hindi and English, April 2026 order | 52 | 15 | 17 | 28.8% |
| Patram, plain request, April 2026 order | 52 | 52 | 0 | 100.0% |
| Baaki, April 2026 order | 52 | 52 | 0 | 100.0% |

The simpler ways only have to show the right three numbers together somewhere on the page, as a sum or in neighbouring cells. Baaki must also put them in the right row. Not on the page counts written-out sums only.

## Damaged copies of the October 2026 order

|  | Cells | Right | Wrong | Refused | Wrong among used | 95% interval | Cells used |
|---|---|---|---|---|---|---|---|
| blur | 88 | 66 | 0 | 22 | 0.0% | 0% to 4.5% (rule of three) | 75.0% |
| lowres | 88 | 79 | 0 | 9 | 0.0% | 0% to 3.8% (rule of three) | 89.8% |
| photocopy | 88 | 55 | 0 | 33 | 0.0% | 0% to 5.5% (rule of three) | 62.5% |
| skew | 88 | 85 | 0 | 3 | 0.0% | 0% to 3.5% (rule of three) | 96.6% |

The damage is simulated. Whole-page read only, without the row crops. The captions above the tables come from the clean copy.

## Smaller versions of the model

|  | Cells | Right | Wrong | Refused | Wrong among used | 95% interval | Cells used |
|---|---|---|---|---|---|---|---|
| bf16 | 156 | 149 | 0 | 7 | 0.0% | 0% to 2.0% (rule of three) | 95.5% |
| int8 | 156 | 149 | 0 | 7 | 0.0% | 0% to 2.0% (rule of three) | 95.5% |
| nf4 | 156 | 146 | 0 | 10 | 0.0% | 0% to 2.1% (rule of three) | 93.6% |

Whole-page read only, without the row crops, for every size. The captions above the tables come from the bf16 model in every row.

## Payslip fields

|  | Cells | Right | Wrong | Refused | Wrong among used | 95% interval | Cells used |
|---|---|---|---|---|---|---|---|
| Clean scans | 160 | 149 | 0 | 11 | 0.0% | 0% to 2.0% (rule of three) | 93.1% |
| Simulated phone photos | 160 | 124 | 0 | 36 | 0.0% | 0% to 2.4% (rule of three) | 77.5% |

All slips are made up. Refused fields are shown empty and the person is asked.

## Identity values that got through

|  | Count |
|---|---|
| Names, account and UAN numbers in the output | 0 |



## Photo to verdict, nobody correcting the reading

|  | Count |
|---|---|
| Cases | 40 |
| Verdict and amount both right | 23 |
| Asked the person to confirm a value | 25 |
| Claimed more than is owed | 0 |



## Public benchmark: CORD-v2 test receipts

|  | Correct | Out of | Share |
|---|---|---|---|
| Total amount | 92 | 95 | 96.8% |
| Item prices found | 242 | 245 | 98.8% |
| Item prices read that are printed | 242 | 265 | 91.3% |

100 receipts, whole numbers compared exactly. CORD-v2 by NAVER Clova, CC BY 4.0. Our own metric, so not comparable with published CORD scores.

## Speed and memory

|  | GPU | Peak GB | Read | Median s | 95th percentile s |
|---|---|---|---|---|---|
| bf16 | Tesla T4, Tesla T4 | 10.39 + 11.12 | SLIP_JSON | 50.22 | 58.07 |
| bf16 | Tesla T4, Tesla T4 | 10.39 + 11.12 | SLIP_MD | 39.98 | 46.88 |
| bf16 | Tesla T4, Tesla T4 | 10.39 + 11.12 | ORDER_TABLE | 75.73 | 560.37 |
| bf16 | Tesla T4, Tesla T4 | 10.39 + 11.12 | ORDER_CAPTIONS | 38.78 | 77.27 |
| bf16 | Tesla T4, Tesla T4 | 10.39 + 11.12 | ORDER_ROW | 6.43 | 20.9 |
| int8 | Tesla T4 | 12.44 | ORDER_TABLE | 61.96 | 159.24 |
| nf4 | Tesla T4 | 9.8 | ORDER_TABLE | 72.99 | 163.05 |



## Cost of reading an order

|  | GPU | Seconds a page | Pages a minute | Cost per 1,000 pages |
|---|---|---|---|---|
| bf16, one read | 2 x T4 | 80.5 | 0.7 | $24.15 |
| bf16, every check | 2 x T4 | 256.4 | 0.2 | $76.94 |
| int8, one read | 1 x T4 | 78.7 | 0.8 | $11.81 |
| nf4, one read | 1 x T4 | 90.4 | 0.7 | $13.55 |

Measured times at $0.54 an hour for each T4, Modal's listed price. The reading itself ran on Kaggle. Loading and idle time are not included. The smaller models were timed on the 45 test pages.

## Failures, worst first

| Where | Printed | Read as | Outcome | Why |
|---|---|---|---|---|
| October 2026 order p8, stone mines stone over 5.0in any | 893 539 1432 | 893 539 1432 | refused | two readings add up and nothing on the page settles it |
| October 2026 order p23, stone mines stacking rejected stones any | 283 174 457 | nothing | missed | the row was not found in the reading |
| October 2026 order p24, sweeping, area A | 523 317 840 | 523 317 840 | refused | two readings add up and nothing on the page settles it |
| October 2026 order p27, guard with arms, area A | 693 418 1111 | nothing | missed | the row was not found in the reading |
| October 2026 order p27, guard with arms, area B | 637 387 1024 | nothing | missed | the row was not found in the reading |
| October 2026 order p27, guard with arms, area C | 579 354 933 | nothing | missed | the row was not found in the reading |
| October 2026 order p28, loading, area A | 523 317 840 | nothing | missed | the row was not found in the reading |
| October 2026 order p28, loading, area B | 437 267 704 | nothing | missed | the row was not found in the reading |
| October 2026 order p28, loading, area C | 350 215 565 | nothing | missed | the row was not found in the reading |
| Maharashtra order, Marathi p6, 28 1 1 | 6000 7549 13549 | not used | refused | a number could not be read |
| Maharashtra order, Marathi p6, 28 1 2 | 5700 7549 13249 | not used | refused | a number could not be read |
| Maharashtra order, Marathi p6, 28 2 1 | 5500 7549 13049 | not used | refused | a number could not be read |
| Maharashtra order, Marathi p6, 28 2 2 | 5200 7549 12749 | not used | refused | a number could not be read |
| Maharashtra order, Marathi p6, 28 3 1 | 5000 7549 12549 | not used | refused | a number could not be read |
| Maharashtra order, Marathi p6, 28 3 2 | 4700 7549 12249 | not used | refused | a number could not be read |

207 in total.
