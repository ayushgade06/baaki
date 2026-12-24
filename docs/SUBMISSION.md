# Submission pack

Closes **28 December 2026, 11:59 PM IST** on HackerEarth. Aim to submit by 6 PM. Only the account owner can submit.

Anything marked **[pending]** needs a measured result. Do not send it with a guess.

## Name and tagline

**Baaki (बाकी)**: photograph a payslip and see what it still owes you, with the government order that proves it.

## Short description

A security guard at a government site is owed a minimum wage that the government prints in a scanned order dozens of pages long. Few workers ever see it. Baaki reads the guard's payslip and the order with Patram 1.5, works out the gap in plain code, and marks the exact printed line.

The hard part is trusting a number read from a scan. A single misread digit could accuse an employer wrongly. Wage orders print each rate as a sum and repeat it elsewhere, so Baaki checks every rate against the paper's own arithmetic: proven, repaired with independent evidence, or refused. When a fact is missing, it says "we cannot tell".

## Write-up (at most 2 pages)

**Problem.** Minimum wages for central-government workplaces change twice a year. They are published as scanned tables by work, skill and city. A payslip shows what was paid, but not what was due.

**Approach.** Patram reads the order page, then each ruled row twice at different sizes. A decoder uses the order's redundancy: basic + allowance = total, a separate allowance table, and the same rate printed again. In the October 2026 order the whole schedule appears in English and again in Hindi, which gives a second, independent printing. A broken sum alone never justifies a repair: changing one digit of `637 + 387 = 1024` leaves roughly 90 to 150 ways to make it add up again, depending on the digit. The payslip is read in two formats and used only where both agree. The model never decides the verdict; Python does, with each legal rule tested.

**Results.** [pending: tables from RESULTS.md, with intervals, baselines, ablation, CORD-v2, speed, cost and quantisation]

**Failures.** [pending: at least five from RESULTS.md] Known limits: two misreads can cancel out and leave a sum that holds; stone-mine tables have no ruled lines, so they get a page read only; Maharashtra verdicts are off because the current order was not available.

**People.** [pending: one honest paragraph from real conversations, or say that none took place]

**Next.** State orders, a checked Hindi and Marathi text, and a worker organisation to test it with.

**Disclosure.** An AI coding assistant wrote code, drafted the translations, which a fluent speaker then checked, and typed the labels from page images before any model run. All payslips are made up. Damaged copies and half of the test photos are simulated.

## Demo walkthrough (about 90 seconds)

1. Open the start page. The stamp on the sample slip is a live check, not a picture.
2. Press **Try a sample slip**. Compare the values with the slip and press **Continue**.
3. Choose **Central government site**, **Security guard, without a weapon**, and any Area A city such as Mumbai. Press **See the result**: ₹6,864.
4. Press **Show me the law**. The line `637 + 387 = 1024` is marked on page 11.
5. Press **Write the letter**. Switch to हिन्दी.
6. Open **Break a digit** and change any digit. Then untick the box to see the decoder refuse.
7. Go back, and answer **I am not sure** to the first question. It says it cannot tell.

## Video, under 3 minutes

| Time | Picture | Words |
|---|---|---|
| 0:00 | Sample slip, stamp lands | "This payslip is short by 6,864 rupees. Here is the order that says so." |
| 0:12 | Scroll the scanned order | "The rate is on page 11 of a 30-page scan." |
| 0:35 | Steps 2 to 5 above, on a phone | One sentence a screen |
| 1:20 | Break a digit | "One misread digit. More than ninety ways to fix the sum. The rest of the order allows only one." |
| 1:55 | Accuracy page | [pending: say only what RESULTS.md says] |
| 2:25 | "I am not sure" | "When a fact is missing, it says so." |
| 2:45 | Start page | A user's words, only if they gave permission. Then the name |

Add captions. Watch once with the sound off.

## Screenshots

- [ ] Start page with the stamp, desktop
- [ ] Result, phone
- [ ] The marked line in the order, desktop
- [ ] Break a digit, repaired and refused
- [ ] An unread value being asked for, phone
- [ ] "We cannot tell"
- [ ] The letter in Hindi or Marathi
- [ ] Accuracy page with real numbers

Take them again after the real readings are in. Until then the rates shown on a development machine come from test readings, not from Patram.

## Checklist

- [ ] Registered on HackerEarth
- [ ] Patram run finished, `RESULTS.md` generated, `frozen-v1` tagged before the test run
- [ ] `git clone` on another computer reproduces `RESULTS.md`
- [ ] Repository public, and the order crops judged fine to share
- [ ] Hosted app opens on a phone when signed out
- [x] A fluent speaker, the project's author, has read the Hindi and Marathi text (24 December 2026)
- [ ] Video under 3:00, write-up under 2 pages, no [pending] left
- [ ] Every link opened while signed out
- [ ] Submitted, confirmation saved
