"""A FAKE reader for tests only: page text written from the hand labels, with chosen misreads.
Nothing here is a Patram result and nothing here is ever written to results/."""
import json, pathlib
from baaki import patram, pipeline

ROOT = pathlib.Path(__file__).parents[1]
NAMES = {"unskilled": "Unskilled", "semi_skilled": "Semi-Skilled/Unskilled Supervisory", "skilled": "Skilled/Clerical", "highly_skilled": "Highly Skilled"}
CAP = {"agriculture": "Agriculture", "mines": "Gypsum Mines, Stone Mines", "construction": "Construction or maintenance of roads", "sweeping": "Sweeping and Cleaning",
       "loading": "loading and unloading", "watch_unarmed": "WATCH & WARD (without arms)", "watch_armed": "WATCH AND WARD (with arms)", "stone_mines": '"STONE MINES"'}


def install(monkeypatch, wrong=None):
    """wrong: {(order, page, work, category, area): (basic, allowance, total)} misread on the page read only."""
    wrong = wrong or {}
    rows = [json.loads(x) for x in open(ROOT / "data/labels/central.jsonl", encoding="utf-8")]
    rows = [r for r in rows if r["work"] != "stone_mines"]
    geo = pipeline.geometry()
    text = {}
    pages = {}
    for r in rows:
        pages.setdefault((r["order"], r["allowance_page"]), {}).setdefault((r["work"], "allowance"), []).append(r)
        pages.setdefault((r["order"], r["page"]), {}).setdefault((r["work"], "rates"), []).append(r)
    order_of = ["agriculture", "mines", "construction", "sweeping", "loading", "watch_unarmed", "watch_armed"]
    for (order, page), tables in pages.items():
        base, html, caps = f"{order}/p{page}", "", []
        for t, ((work, kind), rs) in enumerate(sorted(tables.items(), key=lambda k: (order_of.index(k[0][0]), k[0][1]))):
            caps.append(CAP[work])
            lines = {}
            for r in rs:
                lines.setdefault(NAMES.get(r["category"], r["area"]), []).append(r)
            heads = "" if rs[0]["category"] == "any" else "<tr><th></th>" + "".join(f"<th>{r['area']}</th>" for r in next(iter(lines.values()))) + "</tr>"
            html += "<table>" + heads
            first = len(geo[base][t]["rows"]) - len(lines) if t < len(geo[base]) else 0
            for i, (label, cs) in enumerate(lines.items()):
                show = lambda r, w: "+".join(map(str, w[:2])) + "=" + str(w[2]) if kind == "rates" else str(r["allowance"])
                true = [(r["basic"], r["allowance"], r["total"]) for r in cs]
                read = [wrong.get((order, page, r["work"], r["category"], r["area"]), w) for r, w in zip(cs, true)]
                html += f"<tr><td>{label}</td>" + "".join(f"<td>{show(r, w)}</td>" for r, w in zip(cs, read)) + "</tr>"
                for tail in ("", "/again"):
                    text[f"{base}/t{t}/r{first + i}{tail}", "ORDER_ROW", "bf16"] = dict(text=" | ".join([label, *(show(r, w) for r, w in zip(cs, true if tail else read))]))
            html += "</table>"
        text[base, "ORDER_TABLE", "bf16"] = dict(text=html)
        text[base, "ORDER_CAPTIONS", "bf16"] = dict(text=json.dumps(caps))
    for s in map(json.loads, open(ROOT / "data/payslips/slips.jsonl", encoding="utf-8")):
        money = lambda v: None if v is None else f"{v:,}.00"
        js = {k: money(s[k]) for k in ("basic", "da", "retaining_allowance", "overtime_pay", "gross", "total_deductions", "net")}
        js |= dict(is_wage_slip=True, wage_period=s["wage_period"], designation=s["designation"], paid_days=s["paid_days"], overtime_hours=s["overtime_hours"],
                   other_earnings=[dict(x, amount=money(x["amount"])) for x in s["other_earnings"]], deductions=[dict(x, amount=money(x["amount"])) for x in s["deductions"]])
        md = "\n".join(f"| {a} | {b} |" for a, b in [("Paid Days", s["paid_days"]), ("Overtime hours", s["overtime_hours"]), ("Basic", js["basic"]), ("DA", js["da"]), ("Overtime", js["overtime_pay"]),
                       ("Gross", js["gross"]), ("Total Deductions", js["total_deductions"]), ("Net Pay", js["net"])] if b is not None)
        if s["id"] == "slip/24":                      # the two reads disagree on this one
            md = md.replace(f"| Basic | {js['basic']}", "| Basic | 1.00")
        text[s["id"], "SLIP_JSON", "bf16"], text[s["id"], "SLIP_MD", "bf16"] = dict(text=json.dumps(js)), dict(text=md)
    monkeypatch.setattr(patram, "recorded", lambda: text)
    return text
