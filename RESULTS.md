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

An order prints each rate more than once, mostly in English and again in Hindi. A row missed in one place is covered by the other.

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
| Text already inside the PDF, October 2026 order | 104 | 88 | 0 | 84.6% |
| Tesseract, English, October 2026 order | 104 | 29 | 2 | 27.9% |
| Tesseract, Hindi and English, October 2026 order | 104 | 13 | 18 | 12.5% |
| Baaki, October 2026 order | 104 | 95 | 0 | 91.3% |
| Text already inside the PDF, April 2026 order | 52 | 22 | 1 | 42.3% |
| Tesseract, English, April 2026 order | 52 | 45 | 1 | 86.5% |
| Tesseract, Hindi and English, April 2026 order | 52 | 15 | 17 | 28.8% |
| Baaki, April 2026 order | 52 | 52 | 0 | 100.0% |

The simpler ways only have to print the right sum somewhere on the page. Baaki must also put it in the right row.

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
| Total amount | 86 | 88 | 97.7% |
| Item prices found | 227 | 230 | 98.7% |
| Item prices read that are printed | 227 | 243 | 93.4% |

93 receipts, whole numbers compared exactly. CORD-v2 by NAVER Clova, CC BY 4.0. Our own metric, so not comparable with published CORD scores.

## Speed and memory

|  | GPU | Peak GB | Read | Median s | 95th percentile s |
|---|---|---|---|---|---|
| bf16 | Tesla T4, Tesla T4 | 10.39 + 11.12 | SLIP_JSON | 50.22 | 58.07 |
| bf16 | Tesla T4, Tesla T4 | 10.39 + 11.12 | SLIP_MD | 39.98 | 46.88 |
| bf16 | Tesla T4, Tesla T4 | 10.39 + 11.12 | ORDER_TABLE | 75.73 | 560.37 |
| bf16 | Tesla T4, Tesla T4 | 10.39 + 11.12 | ORDER_CAPTIONS | 38.78 | 77.27 |
| bf16 | Tesla T4, Tesla T4 | 10.39 + 11.12 | ORDER_ROW | 6.43 | 20.9 |



## Cost of reading an order

|  | Seconds a page | Pages a minute | Cost per 1,000 pages |
|---|---|---|---|
| One read | 80.5 | 0.7 | $16.55 |
| Every check | 256.4 | 0.2 | $52.71 |

Times are from the GPU named above. Cost applies $0.74 an hour, the listed price of a Modal L4, to those times; an L4 itself was not timed unless it is named above. Idle time is not included.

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
