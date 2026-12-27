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

**Results.** Scored once, after the code was frozen. Central orders: 147 of 156 printed rates right, 0 wrong, 9 refused. All 104 different rates the app answers with from those two orders are right. Payslips: 273 of 320 fields right, 0 wrong, 47 left for the worker. Photo to verdict with nobody correcting: 23 of 40 fully right, 0 false accusations, and it asked in the other 17. The 8-bit model reads the same 149 of 156 in a single page read as the full one, on one T4 instead of two. Every table is in RESULTS.md.

**Failures.** Every rate in the Marathi order is refused, because the model misreads its dense tables. A garbled Hindi heading and missing plus signs cost six rates that were read correctly. Without the checks, no central test rate was wrong either, so their value shows in the break-a-digit test. Two misreads can cancel out and leave a sum that holds. Stone-mine tables have no ruled lines, so they get a page read only.

**People.** No worker has used it yet.

**Next.** State orders and a worker organisation to test it with.

**Disclosure.** An AI coding assistant wrote code, drafted the translations, which a fluent speaker then checked, and typed the labels from page images before any model run. All payslips are made up. Damaged copies and half of the test photos are simulated.

## Demo walkthrough (about 90 seconds)

1. Open the start page. The stamp on the sample slip is a live check, not a picture.
2. Press **Try a sample slip**. Only one of the two readings showed the paid days, so Baaki asks. Type 26 and press **Continue**.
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
| 1:55 | Accuracy page | "On 156 printed rates kept aside for the test: 147 right, 9 refused, none wrong." |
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

- [x] Registered on HackerEarth
- [x] Patram run finished, `RESULTS.md` generated, `frozen-v1` tagged before the test run
- [ ] `git clone` on another computer reproduces `RESULTS.md`
- [x] Repository public, and the order crops judged fine to share
- [ ] Hosted app opens on a phone when signed out
- [x] A fluent speaker, the project's author, has read the Hindi and Marathi text (24 December 2026)
- [ ] Video under 3:00, write-up under 2 pages, no [pending] left
- [ ] Every link opened while signed out
- [ ] Submitted, confirmation saved
