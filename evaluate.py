"""Score recorded Patram readings against the hand labels. CPU only, no network.

  python evaluate.py --split dev            look at development data as often as you like
  python evaluate.py --fit                  learn digit confusions from development orders -> data/confusion.json
  python evaluate.py --split test --write   the reported run -> RESULTS.md and results/results.json

It never fills a gap: without recorded readings it stops and writes nothing."""
from __future__ import annotations
import argparse, json, pathlib, random, re, sys
from collections import Counter, defaultdict
from decimal import Decimal as D

from baaki import decoder as d, engine, orders as o, patram, payslip, pipeline
from baaki.digits import SUM_RE, ascii_digits, money

ROOT = pathlib.Path(__file__).parent
RUNS = {"dev": {"central-2025-10": [(1, 8), (9, 18)], "maharashtra-2025-01": [(4, 5)]},
        "test": {"central-2026-10": [(1, 15), (16, 30)], "central-2026-04": [(1, 15)], "maharashtra-2025-01": [(6, 8)]}}
STAGES = [("As read, no checks", None), ("Keep only sums that add up", set()), ("Plus allowance table and industry group", {"C2", "C3"}),
          ("Plus the rate printed elsewhere (full)", {"C2", "C3", "C4"})]
load = lambda p: [json.loads(x) for x in open(ROOT / p, encoding="utf-8")]


def labels(order: str) -> list[dict]:
    return [r for r in load("data/labels/maharashtra.jsonl" if order.startswith("maha") else "data/labels/central.jsonl") if r["order"] == order]


def cells_of(order, runs, suffix="", dtype="bf16", rows=True):
    f = pipeline.maharashtra_cells if order.startswith("maha") else pipeline.central_cells
    return [x for a, b in runs for x in f(order, range(a, b + 1), pipeline.geometry(), suffix, dtype, rows)[0]]


def outcomes(order, runs, use, suffix="", dtype="bf16", rows=True, tau=.5, pages=None, together=True) -> list[dict]:
    """One outcome for every labelled cell: right, wrong, refused or missed. Nothing is left out."""
    printed = cells_of(order, runs, suffix, dtype, rows)
    if use is None:
        got = [d.Decision(x.cell.key, "AS_READ", d._as_int(x.cell.reads[0]), x.cell.reads[0]) for x in printed]
    else:
        got = d.decode([x.cell for x in printed], pipeline.costs(), tau, use)
    by = defaultdict(list)
    for x, dec in zip(printed, got):
        by[x.page, x.key].append((x, dec))
    out = []
    for r in labels(order):
        if not any(a <= r["page"] <= b for a, b in runs) or (pages and r["page"] not in pages):
            continue
        true = (r["basic"], r["allowance"], r["total"])
        hit = by.pop((r["page"], (r["work"], r["category"], r["area"])), None)
        x, dec = hit[0] if hit else (None, None)
        res = "missed" if dec is None else "refused" if dec.value is None else "right" if tuple(dec.value) == true else "wrong"
        out.append(dict(order=order, page=r["page"], key=f"{r['work']} {r['category']} {r['area']}", true=true, result=res, value=dec and dec.value, status=dec and dec.status,
                        read=x and x.cell.reads[0], evidence=dec and dec.evidence, reason=dec.reason if dec else "the row was not found in the reading", unit=r["unit"]))
    return out


def rates(rows):
    n = Counter(r["result"] for r in rows)
    used = n["right"] + n["wrong"]
    return n, used, (n["wrong"] / used if used else 0.0), (used / len(rows) if rows else 0.0)


def interval(rows, stat, reps=2000):
    """95% interval, resampling whole pages because errors on one page are not independent."""
    pages = defaultdict(list)
    for r in rows:
        pages[r["order"], r["page"]].append(r)
    p, rng = list(pages.values()), random.Random(0)
    v = sorted(stat([r for g in rng.choices(p, k=len(p)) for r in g]) for _ in range(reps))
    return v[int(.025 * reps)], v[int(.975 * reps) - 1]


pct = lambda x: f"{100 * x:.1f}%"


def line(name, rows, ci=True):
    n, used, wrong, cover = rates(rows)
    span = "{} to {}".format(*map(pct, interval(rows, lambda r: rates(r)[2]))) if ci else ""
    if ci and not n["wrong"] and used:
        span = f"0% to {pct(min(1, 3 / used))} (rule of three)"        # a bootstrap of zero errors is always zero
    return [name, len(rows), n["right"], n["wrong"], n["refused"] + n["missed"], pct(wrong), *([span] if ci else []), pct(cover)]


def sums_in(text: str) -> Counter:
    return Counter(tuple(int(x) for x in m) for m in SUM_RE.findall(ascii_digits(text)))


def seen(true: Counter, text: str) -> int:
    """How many true sums the text shows, written as a sum or as three numbers side by side in a table row."""
    text, sums = ascii_digits(text), sums_in(text)
    side = lambda t: len(re.findall(r"(?<!\d){}\D{{1,60}}{}\D{{1,60}}{}(?!\d)".format(*t), text))
    return sum(min(n, max(sums[t], side(t))) for t, n in true.items())


def baseline(order, pages, text_of) -> list | None:
    """A page of plain text has no cells, so it is scored kindly: is each true sum anywhere on its page?"""
    found = total = extra = 0
    for p in pages:
        true = Counter((r["basic"], r["allowance"], r["total"]) for r in labels(order) if r["page"] == p)
        if not true:
            continue
        text = text_of(p)
        if text is None:
            return None
        got = sums_in(text)
        found += seen(true, text)
        extra += sum((got - true).values())
        total += sum(true.values())
    return [total, found, extra, pct(found / total)]


def served(orders) -> list[list]:
    """The rates the app answers with: one per job and area, after its printings in the order are combined."""
    import sqlite3
    con, out = sqlite3.connect(pipeline.DB), []
    for k in orders:
        true = {(r["work"], r["category"], r["area"]): (r["basic"], r["allowance"], r["total"]) for r in labels(k)}
        got = {tuple(x[:3]): x[3:] for x in con.execute("SELECT work, category, area, basic, allowance, total FROM rates WHERE order_id=? AND status!='UNREADABLE'", [k])}
        right = sum(got.get(key) == v for key, v in true.items())
        out.append([k, len(true), right, len(got) - right, len(set(true) - set(got))])
    con.close()
    return out


def plain(order):
    def f(p):
        r = patram.recorded().get((f"{order}/p{p}/raw", "PLAIN", "bf16"))
        return r and r["text"]
    return f


def pdf_text(order):
    import pymupdf
    f = ROOT / f"data/orders/pdf/{order}.pdf"
    if not f.exists():                                             # fetched by tools/get_orders.py
        return None
    doc = pymupdf.open(f)
    return lambda p: doc[p - 1].get_text()


def tesseract(order, lang):
    """Recorded by notebooks/baaki-tesseract.py on the same page images Patram gets."""
    f = ROOT / "results/raw/tesseract.json"
    got = {x["id"]: x["text"] for x in json.loads(f.read_text(encoding="utf-8")) if x["lang"] == lang} if f.exists() else {}
    return (lambda p: got.get(f"{order}/p{p}/raw")) if got else None


def slip_rows(split, dtype="bf16"):
    out, reads = [], {}
    for s in load("data/payslips/slips.jsonl"):
        if s["split"] != split or (s["id"], "SLIP_JSON", dtype) not in patram.recorded():
            continue
        r = reads[s["id"]] = payslip.read(None, s["id"], dtype)
        for k in ("paid_days", "basic", "da", "overtime_hours", "overtime_pay", "gross", "total_deductions", "net"):
            true, got = None if s[k] is None else D(str(s[k])), money(r.values.get(k))
            sure = bool(r.confident.get(k))
            out.append(dict(order=s["id"], page=0, key=f"{s['id']} {k}", true=(s[k],), read=(r.values.get(k),), value=(r.values.get(k),), photo=s["photo"],
                            result="refused" if not sure else "right" if true == got else "wrong", evidence=None, reason="the two reads or the slip's sums disagree"))
    return out, reads


def rupiah(s) -> str | None:
    """CORD prints whole rupiah with either separator: 45.500, 45,500 and 45,500.00 are the same amount."""
    s = re.sub(r"[.,]00?$", "", re.sub(r"[^\d.,]", "", str(s or "")))
    return re.sub(r"\D", "", s) or None


def cord():
    got = [r for (i, p, _), r in patram.recorded().items() if i.startswith("cord/") and p == "CORD_JSON" and r.get("truth")]
    if not got:
        return None
    totals = right = tp = printed = read = 0
    for r in got:
        js, t = payslip.parse_json(r["text"]) or {}, r["truth"]
        if rupiah(t["total"]):
            totals += 1
            right += rupiah(js.get("total")) == rupiah(t["total"])
        a = Counter(filter(None, map(rupiah, t["prices"])))
        b = Counter(filter(None, (rupiah(x.get("price")) for x in js.get("items") or [] if isinstance(x, dict))))
        tp, printed, read = tp + sum((a & b).values()), printed + sum(a.values()), read + sum(b.values())
    return table("Public benchmark: CORD-v2 test receipts", ["", "Correct", "Out of", "Share"], [["Total amount", right, totals, pct(right / max(1, totals))],
                 ["Item prices found", tp, printed, pct(tp / max(1, printed))], ["Item prices read that are printed", tp, read, pct(tp / max(1, read))]],
                 f"{len(got)} receipts, whole numbers compared exactly. CORD-v2 by NAVER Clova, CC BY 4.0. Our own metric, so not comparable with published CORD scores.")


GPU_HOUR = 0.54          # US dollars for one T4 on Modal, listed price in December 2026


def cost():
    """Time to read a page once, to read it the way Baaki does (page, captions, every row twice), and with a smaller model."""
    page, full = defaultdict(float), defaultdict(float)
    small = {"int8": [], "nf4": []}
    for (i, p, q), r in patram.recorded().items():
        if not re.match(r"central-[^~]+$", i):
            continue
        if q == "bf16" and p in ("ORDER_TABLE", "ORDER_CAPTIONS", "ORDER_ROW"):
            k = "/".join(i.split("/")[:2])
            full[k] += r["seconds"]
            page[k] += r["seconds"] if p == "ORDER_TABLE" else 0
        elif q in small and p == "ORDER_TABLE":
            small[q].append(r["seconds"])
    if not page:
        return None
    row = lambda name, gpus, v: [name, f"{gpus} x T4", f"{sum(v) / len(v):.1f}", f"{60 * len(v) / sum(v):.1f}", f"${sum(v) / len(v) / 3600 * GPU_HOUR * gpus * 1000:.2f}"]
    return table("Cost of reading an order", ["", "GPU", "Seconds a page", "Pages a minute", "Cost per 1,000 pages"],
                 [row("bf16, one read", 2, list(page.values())), row("bf16, every check", 2, [full[k] for k in page])] + [row(f"{q}, one read", 1, v) for q, v in small.items() if v],
                 f"Measured times at ${GPU_HOUR} an hour for each T4, Modal's listed price. The reading itself ran on Kaggle. Loading and idle time are not included. The smaller models were timed on the 45 test pages.")


NEEDED = ("paid_days", "basic", "da", "retaining_allowance", "overtime_hours", "overtime_pay")


def cases(reads) -> list[dict]:
    """Photo to verdict with nobody correcting the reading. A doubtful field gives CANNOT_TELL, as the app asks for it."""
    from baaki import app
    out = []
    for c in load("data/cases/cases.jsonl"):
        r = reads.get(c["slip"])
        if not r:
            continue
        v = {k: r.values.get(k) for k in NEEDED}
        others = [money(x["amount"]) for x in r.values.get("other_earnings") or []]
        sure = all(r.confident.get(k) for k in NEEDED) and None not in others
        if sure:
            f = {k: str(money(x)) for k, x in v.items() if x is not None} | dict(other_earnings=str(sum(others, D(0))))
            got = app.run_check(app.Check(fields=f, period=r.values.get("wage_period") or "", sphere=c["sphere"] or "unknown", work=c["work"], category=c["category"], area=c["area"]))
        else:
            got = dict(verdict=engine.CANNOT_TELL, short_by=0)
        out.append(dict(id=c["id"], want=c["verdict"], got=got["verdict"], ok=(got["verdict"], got["short_by"]) == (c["verdict"], c["short_by"]), asked=not sure,
                        want_by=c["short_by"], got_by=got["short_by"], false_accusation=got["verdict"] == "SHORT" and got["short_by"] > c["short_by"]))
    return out


def fit():
    pairs = []
    for order, runs in RUNS["dev"].items():
        printed = {(x.page, x.key): x for x in cells_of(order, runs)}
        for r in labels(order):
            x = printed.get((r["page"], (r["work"], r["category"], r["area"])))
            for read in x.cell.reads if x else []:
                pairs += [(str(t), g) for t, g in zip((r["basic"], r["allowance"], r["total"]), read) if g and g.isdigit()]
    if not pairs:
        sys.exit("No development readings recorded, so there is nothing to learn from.")
    (ROOT / "data/confusion.json").write_text(json.dumps(pairs))
    print(len(pairs), "numbers,", sum(a != b for a, b in pairs), "misread; written to data/confusion.json")


def table(title, columns, rows, note=""):
    return dict(title=title, columns=columns, rows=[[plainly(c) for c in r] for r in rows], note=note)


NAMES = {"central-2025-10": "October 2025 order", "central-2026-04": "April 2026 order", "central-2026-10": "October 2026 order", "maharashtra-2025-01": "Maharashtra order, Marathi",
         "None None None": "not used", "watch_unarmed any": "guard without arms, area", "watch_armed any": "guard with arms, area", "sweeping any": "sweeping, area", "loading any": "loading, area"}


def plainly(cell) -> str:
    """Internal ids as a reader would say them. Changes words only, never a number."""
    s = str(cell)
    for k, v in NAMES.items():
        s = s.replace(k, v)
    return re.sub(r"(?<=[a-z])_(?=[a-z0-9])", " ", s)


COLS = ["", "Cells", "Right", "Wrong", "Refused", "Wrong among used", "95% interval", "Cells used"]


def evaluate(split: str) -> dict:
    runs = {k: v for k, v in RUNS[split].items() if any((f"{k}/p{p}", "ORDER_TABLE", "bf16") in patram.recorded() for a, b in v for p in range(a, b + 1))}
    if not runs:
        sys.exit(f"No Patram readings for the {split} split in results/raw/, so there is nothing to score.")
    missing = [k for k in RUNS[split] if k not in runs]
    tables, full = [], {k: outcomes(k, v, STAGES[-1][1]) for k, v in runs.items()}
    central = [k for k in runs if k.startswith("central")]
    tables.append(table("Printed rates, by order", COLS, [line(k, r) for k, r in full.items()], "Refused includes rows the reading missed. Refused rates are never used in a verdict."))
    if pipeline.DB.exists():
        tables.append(table("Rates the app answers with", ["", "Different rates", "Right", "Wrong", "No answer"], served(central),
                            "The October 2026 order prints its rates in English and again in Hindi, so a row missed in one place is covered by the other."))
    tables.append(table("What each check adds, central orders", COLS, [line(name, [x for k in central for x in outcomes(k, runs[k], use)]) for name, use in STAGES]))
    rows = []
    for k in central:
        pages = sorted({r["page"] for r in labels(k)})
        for name, f in (("Text already inside the PDF", pdf_text(k)), ("Tesseract, English", tesseract(k, "eng")), ("Tesseract, Hindi and English", tesseract(k, "hin+eng")), ("Patram, plain request", plain(k))):
            b = baseline(k, pages, f) if f else None
            if b:                                               # a method that was not run gets no row
                rows.append([f"{name}, {k}", *b])
        n = rates(full[k])[0]
        rows.append([f"Baaki, {k}", len(full[k]), n["right"], n["wrong"], pct(n["right"] / len(full[k]))])
    tables.append(table("Against simpler ways to read the order", ["", "Printed sums", "Found", "Not on the page", "Found, share"], rows, "The simpler ways only have to show the right three numbers together somewhere on the page, as a sum or in neighbouring cells. Baaki must also put them in the right row. Not on the page counts written-out sums only."))
    stress = [(k, [x for x in outcomes("central-2026-10", RUNS["test"]["central-2026-10"], STAGES[-1][1], "~" + k, rows=False, pages=STRESS)])
              for k in ("blur", "lowres", "photocopy", "skew") if split == "test" and any(i[0].endswith("~" + k) for i in patram.recorded())]
    if stress:
        tables.append(table("Damaged copies of the October 2026 order", COLS, [line(k, r) for k, r in stress], "The damage is simulated. Whole-page read only, without the row crops. The captions above the tables come from the clean copy."))
    one = lambda q: [x for k in central for x in outcomes(k, runs[k], STAGES[-1][1], dtype=q, rows=False)]
    quant = [(q, one(q)) for q in ("int8", "nf4") if any(i[2] == q for i in patram.recorded())]
    if quant:
        tables.append(table("Smaller versions of the model", COLS, [line("bf16", one("bf16"))] + [line(q, r) for q, r in quant], "Whole-page read only, without the row crops, for every size. The captions above the tables come from the bf16 model in every row."))
    srows, reads = slip_rows(split)
    if srows:
        tables.append(table("Payslip fields", COLS, [line("Clean scans", [r for r in srows if not r["photo"]]), line("Simulated phone photos", [r for r in srows if r["photo"]])],
                            "All slips are made up. Refused fields are shown empty and the person is asked."))
        ids = json.dumps([[r.values for r in reads.values()]])
        tables.append(table("Identity values that got through", ["", "Count"], [["Names, account and UAN numbers in the output", len(re.findall(r"Kamgar|SAMPLE-", ids))]]))
    cs = cases(reads) if split == "test" and reads and pipeline.DB.exists() else []
    if cs:
        tables.append(table("Photo to verdict, nobody correcting the reading", ["", "Count"], [["Cases", len(cs)], ["Verdict and amount both right", sum(c["ok"] for c in cs)],
                      ["Asked the person to confirm a value", sum(c["asked"] for c in cs)], ["Claimed more than is owed", sum(c["false_accusation"] for c in cs)]]))
    if c := cord():
        tables.append(c)
    bench = [json.loads(f.read_text()) for f in sorted((ROOT / "results/raw").glob("bench-*.json")) if "cord" not in f.name]
    if bench:
        tables.append(table("Speed and memory", ["", "GPU", "Peak GB", "Read", "Median s", "95th percentile s"],
                            [[b["dtype"], ", ".join(b["gpus"]), " + ".join(map(str, b["peak_gb"])), k, v["median"], v["p95"]] for b in bench for k, v in b["seconds"].items()]))
    if c := cost():
        tables.append(c)
    bad = [r for k in full for r in full[k] if r["result"] != "right"] + [x for _, r in stress for x in r if x["result"] == "wrong"] + [r for r in srows if r["result"] != "right"]
    bad.sort(key=lambda r: r["result"] != "wrong")
    tables.append(table("Failures, worst first", ["Where", "Printed", "Read as", "Outcome", "Why"], [[f"{r['order']} p{r['page']}, {r['key']}" if r["page"] else r["key"], *(" ".join(map(str, r[k] or ["nothing"])) for k in ("true", "read")),
                        r["result"], r["reason"] or "passed every check but is wrong"] for r in bad[:15]], f"{len(bad)} in total."))
    n = Counter(x["result"] for k in central for x in full[k])
    summary = f"{sum(n.values())} printed rates in central orders: {n['right']} right, {n['wrong']} wrong, {n['refused'] + n['missed']} refused." + (f" Not read yet: {', '.join(missing)}." if missing else "")
    return dict(split=split, model="bharatgenai/Patram1.5-7B", summary=summary, tables=tables, wrong=n["wrong"])


STRESS = {1, 3, 5, 9, 11, 12, 13, 16, 19, 20, 24, 26, 27, 28}


def markdown(r: dict) -> str:
    out = ["# Results", "", f"Split: {r['split']}. Model: {r['model']}. Rebuild with `uv run python evaluate.py --split {r['split']} --write`.", "", r["summary"], ""]
    for t in r["tables"]:
        out += [f"## {t['title']}", "", "| " + " | ".join(t["columns"]) + " |", "|" + "---|" * len(t["columns"]), *("| " + " | ".join(c.replace("|", "/") for c in x) + " |" for x in t["rows"]), "", t["note"], ""]
    return "\n".join(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--split", choices=["dev", "test"], default="dev"); ap.add_argument("--fit", action="store_true"); ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    if a.fit:
        sys.exit(fit())
    r = evaluate(a.split)
    print(markdown(r).encode(sys.stdout.encoding or "utf-8", "replace").decode(sys.stdout.encoding or "utf-8"))
    if a.write:
        (ROOT / "RESULTS.md").write_text(markdown(r), encoding="utf-8")
        (ROOT / "results").mkdir(exist_ok=True)
        (ROOT / "results/results.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
