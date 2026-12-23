"""60 synthetic wage slips in 6 layouts, their true fields, and 40 end-to-end cases.

Expected rupees are fixed here by construction (pay = due - gap), without importing the wage engine,
so the engine is tested against numbers it did not produce. Slips 00-19 are for development, 20-59 for
test. Half of the test slips get a simulated phone photo (angle, shadow, blur, noise, JPEG); they were
NOT printed and photographed by a person. Names are invented and identity numbers are visibly fake."""
import json, pathlib, random, sys
import cv2, numpy as np, pymupdf

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parents[1]
IMG = HERE / "img"
IMG.mkdir(exist_ok=True)
LABELS = [json.loads(x) for x in open(ROOT / "data/labels/central.jsonl", encoding="utf-8")]
PERIOD = {"central-2025-10": ["November 2025", "January 2026"], "central-2026-04": ["May 2026", "August 2026"],
          "central-2026-10": ["October 2026", "November 2026"]}
JOBS = {"agriculture": "Farm Worker", "mines": "Mine Worker", "construction": "Construction Worker", "sweeping": "Housekeeping Staff",
        "loading": "Loader", "watch_unarmed": "Security Guard", "watch_armed": "Armed Guard", "stone_mines": "Stone Breaker"}
CITY = {"A": ["Pune", "Nagpur", "Delhi", "Chennai"], "B": ["Jaipur", "Bhopal", "Surat", "Indore"], "C": ["Satara", "Alwar", "Hosur"]}


def inr(n, dec=True):
    s = str(int(n))
    if len(s) > 3:
        h, t = s[:-3], s[-3:]
        parts = []
        while h:
            parts.insert(0, h[-2:]); h = h[:-2]
        s = ",".join(parts) + "," + t
    return s + (".00" if dec else "")


CSS = "body{font-family:sans-serif;font-size:11pt;color:#111}table{border-collapse:collapse;width:100%}h2,h3,p{margin:4px 0}td,th{padding:4px 6px}"
B = "border:1px solid #333;"


def rows(pairs, style="", n=False):
    return "".join(f'<tr><td style="{style}">{k}</td><td style="{style}text-align:right">{v}</td></tr>' for k, v in pairs)


def html(t, layout, i):
    d = layout != 2
    m = lambda x: inr(x, d)
    earn = [("Basic", t["basic"])] + ([("DA", t["da"])] if t["da"] else []) + [(x["name"], x["amount"]) for x in t["other_earnings"]]
    if t["overtime_pay"]:
        earn.append(("Overtime", t["overtime_pay"]))
    ded = [(x["name"], x["amount"]) for x in t["deductions"]]
    days = "" if t["paid_days"] is None else str(t["paid_days"])
    mark = '<p style="color:#888;font-size:9pt">SYNTHETIC SAMPLE - NOT A REAL WAGE SLIP</p>'
    who, acc, uan = f"Namuna Kamgar {i:02d}", f"SAMPLE-ACC-{i:04d}", f"SAMPLE-UAN-{i:04d}"
    ot = [("Overtime hours", str(t["overtime_hours"]))] if t["overtime_hours"] else []
    if layout == 0:      # Form V style register
        body = f'<h3 style="text-align:center">FORM V - WAGE SLIP</h3><p style="text-align:center">[See rule 52]</p><table>' + rows(
            [("1. Name of establishment", f"Udaharan Services {i:02d}"), ("2. Name of employee", who), ("3. UAN", uan), ("4. Bank account", acc),
             ("5. Designation", t["designation"]), ("6. Wage period", t["wage_period"]), ("7. No. of days worked (paid days)", days), *ot,
             *[(f"{8+k}. {a}", m(b)) for k, (a, b) in enumerate(earn)], ("Gross wages payable", m(t["gross"])),
             *[(f"Deduction: {a}", m(b)) for a, b in ded], ("Total deductions", m(t["total_deductions"])), ("Net wages paid", m(t["net"]))], B) + "</table>"
    elif layout in (1, 4):  # side by side; layout 4 has Hindi labels
        hi = layout == 4
        L = (lambda s: {"Basic": "मूल वेतन / Basic", "DA": "महंगाई भत्ता / DA", "HRA": "मकान भत्ता / HRA", "PF": "भविष्य निधि / PF"}.get(s, s)) if hi else (lambda s: s)
        k = max(len(earn), len(ded))
        e, c = earn + [("", None)] * (k - len(earn)), ded + [("", None)] * (k - len(ded))
        tr = "".join(f'<tr><td style="{B}">{L(a)}</td><td style="{B}text-align:right">{m(b) if b is not None else ""}</td><td style="{B}">{L(x)}</td><td style="{B}text-align:right">{m(y) if y is not None else ""}</td></tr>' for (a, b), (x, y) in zip(e, c))
        head = ["वेतन पर्ची / Pay Slip", "आय / Earnings", "कटौती / Deductions", "सकल / Gross Earnings", "कुल कटौती / Total Deductions", "शुद्ध वेतन / Net Pay", "भुगतान दिवस / Paid Days"] if hi else \
               ["Pay Slip", "Earnings", "Deductions", "Gross Earnings", "Total Deductions", "Net Pay", "Paid Days"]
        body = f'<h2>Namuna Facility Management</h2><p>{head[0]} for {t["wage_period"]}</p><table><tr><td>Name: {who}</td><td>Designation: {t["designation"]}</td></tr><tr><td>A/C: {acc}</td><td>{head[6]}: {days}</td></tr>' + \
               (f'<tr><td>Overtime hours: {t["overtime_hours"]}</td><td></td></tr>' if t["overtime_hours"] else "") + \
               f'</table><p> </p><table><tr><th style="{B}">{head[1]}</th><th style="{B}">Amount</th><th style="{B}">{head[2]}</th><th style="{B}">Amount</th></tr>{tr}<tr><td style="{B}"><b>{head[3]}</b></td><td style="{B}text-align:right"><b>{m(t["gross"])}</b></td><td style="{B}"><b>{head[4]}</b></td><td style="{B}text-align:right"><b>{m(t["total_deductions"])}</b></td></tr></table><h3>{head[5]}: {m(t["net"])}</h3>'
    elif layout == 2:    # narrow counter print, whole rupees
        ln = lambda a, b: f"{a:<22}{b:>12}<br/>".replace(" ", "&nbsp;")
        body = f'<div style="font-family:monospace;font-size:12pt"><b>WAGE SLIP</b><br/>{t["wage_period"]}<br/>{"-"*34}<br/>' + ln("NAME", who[-15:][:12]) + ln("DESG", "") + t["designation"] + "<br/>" + ln("PAID DAYS", days) + \
               "".join(ln(a.upper(), b) for a, b in ot) + "-" * 34 + "<br/>" + "".join(ln(a.upper(), m(b)) for a, b in earn) + ln("GROSS", m(t["gross"])) + "".join(ln(a.upper(), m(b)) for a, b in ded) + \
               ln("TOTAL DEDUCTION", m(t["total_deductions"])) + "-" * 34 + "<br/>" + ln("NET PAY", m(t["net"])) + "</div>"
    elif layout == 3:    # one wide register row
        cols = [("Designation", t["designation"]), ("Paid days", days), *ot, *[(a, m(b)) for a, b in earn], ("Gross", m(t["gross"])), *[(a, m(b)) for a, b in ded], ("Total Deduction", m(t["total_deductions"])), ("Net", m(t["net"]))]
        body = f'<h3>Wage register extract - {t["wage_period"]}</h3><p>Employee: {who} &nbsp; Bank: {acc}</p><table style="font-size:8pt"><tr>' + "".join(f'<th style="{B}">{a}</th>' for a, _ in cols) + "</tr><tr>" + "".join(f'<td style="{B}">{b}</td>' for _, b in cols) + "</tr></table>"
    else:                # letterhead, two lists
        body = f'<h2 style="color:#234">UDAHARAN MANPOWER</h2><p>Salary statement, {t["wage_period"]}</p><p>Mr/Ms {who}, {t["designation"]}. UAN {uan}</p><p>Days payable: {days}</p>' + "".join(f"<p>{a}: {b}</p>" for a, b in ot) + \
               "<h3>What you earned</h3><table>" + rows([(a, "Rs. " + m(b)) for a, b in earn] + [("Gross", "Rs. " + m(t["gross"]))]) + "</table><h3>What was cut</h3><table>" + rows([(a, "Rs. " + m(b)) for a, b in ded] + [("Total deductions", "Rs. " + m(t["total_deductions"]))]) + f'</table><h3>Net pay: Rs. {m(t["net"])}</h3>'
    return mark + body


def draw(t, layout, i):
    w, h = (780, 330) if layout == 3 else (330, 520) if layout == 2 else (560, 640)
    page = pymupdf.open().new_page(width=w, height=h)
    page.insert_htmlbox(pymupdf.Rect(26, 22, w - 26, h - 16), html(t, layout, i), css=CSS)
    p = page.get_pixmap(dpi=170, colorspace=pymupdf.csRGB)
    return np.frombuffer(p.samples, np.uint8).reshape(p.height, p.width, 3).copy()


def photo(img, seed):
    r = np.random.default_rng(seed)
    h, w = img.shape[:2]
    H, W = int(h * 1.16), int(w * 1.16)
    base = np.full((H, W, 3), r.integers(70, 150, 3), np.uint8)
    j = lambda: r.uniform(-.022, .022, 2) * (w, h)
    o = np.float32([W - w, H - h]) / 2
    dst = np.float32([o + p + j() for p in ((0, 0), (w, 0), (w, h), (0, h))])
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), dst)
    out = cv2.warpPerspective(img, M, (W, H), dst=base, flags=cv2.INTER_AREA, borderMode=cv2.BORDER_TRANSPARENT).astype(np.float32)
    gx = np.linspace(r.uniform(.72, 1), r.uniform(.72, 1), W)[None, :, None]
    out = out * gx * np.linspace(r.uniform(.85, 1), 1, H)[:, None, None]
    out = cv2.GaussianBlur(out, (0, 0), r.uniform(.5, 1.0)) + r.normal(0, 4, out.shape)
    return np.clip(out, 0, 255).astype(np.uint8)


def build():
    rng = random.Random(20261223)
    slips, cases = [], []
    # test cases: 18 short, 12 fine, 10 where no verdict is possible
    kinds = ["SHORT"] * 18 + ["OK"] * 12 + ["NO_ORDER_FOR_PERIOD"] * 3 + ["SPHERE_UNKNOWN"] * 2 + ["PIECE_RATE"] * 2 + ["CATEGORY_UNKNOWN"] + ["PAID_DAYS_MISSING"] * 2
    rng.shuffle(kinds)
    for i in range(60):
        kind = kinds[i - 20] if i >= 20 else rng.choice(["SHORT", "OK"])
        pool = [x for x in LABELS if x["lang"] == "en" and (x["split"] == "dev") == (i < 20) and (x["unit"] == "piece") == (kind == "PIECE_RATE")]
        r = rng.choice(pool)
        days = rng.choice([26, 26, 25, 24, 22, 20, 13])
        due = r["total"] * days
        ot_h = rng.choice([0, 0, 0, 8, 12]) if kind in ("SHORT", "OK") else 0
        ot_due = 2 * r["total"] * ot_h // 8 if ot_h else 0        # 8 and 12 hours give whole rupees
        gap = rng.choice([days * k for k in (18, 45, 96, 150, 210, 264)]) if kind == "SHORT" else 0
        core = due - gap + (rng.choice([0, 0, 350, 1200]) if kind == "OK" else 0)
        ot_cut = rng.choice([0, ot_due // 2]) if kind == "SHORT" and ot_h else 0
        da = rng.choice([0, core // 4 // 10 * 10, core // 3 // 10 * 10])
        others = [{"name": n, "amount": a} for n, a in rng.sample([("HRA", 1000), ("Conveyance", 800), ("Washing Allowance", 250)], rng.choice([0, 1, 2]))]
        gross = core + sum(x["amount"] for x in others) + ot_due - ot_cut
        cuts = [{"name": "PF", "amount": core * 12 // 100}, {"name": "ESI", "amount": gross * 75 // 10000}] + ([{"name": "Uniform", "amount": 300}] if rng.random() < .4 else [])
        cut = sum(x["amount"] for x in cuts)
        period = rng.choice(["February 2024", "July 2024"]) if kind == "NO_ORDER_FOR_PERIOD" else rng.choice(PERIOD[r["order"]])
        t = dict(id=f"slip/{i:02d}", split="dev" if i < 20 else "test", layout=i % 6, photo=i >= 20 and i % 2 == 1, wage_period=period, designation=JOBS[r["work"]],
                 paid_days=None if kind == "PAID_DAYS_MISSING" else days, overtime_hours=ot_h or None, basic=core - da, da=da or None, retaining_allowance=None,
                 overtime_pay=(ot_due - ot_cut) or None, other_earnings=others, gross=gross, deductions=cuts, total_deductions=cut, net=gross - cut)
        img = draw(t, t["layout"], i)
        cv2.imwrite(str(IMG / f"{i:02d}.jpg"), (photo(img, i) if t["photo"] else img)[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 82 if t["photo"] else 92])
        slips.append(t)
        if i >= 20:
            expect = dict(verdict=kind, short_by=gap + ot_cut) if kind in ("SHORT", "OK") else dict(verdict="CANNOT_TELL", short_by=0, reason=kind)
            cases.append(dict(id=f"case/{i:02d}", slip=t["id"], sphere=None if kind == "SPHERE_UNKNOWN" else "central", work=r["work"],
                              category=None if kind == "CATEGORY_UNKNOWN" else r["category"], area=r["area"],
                              city=rng.choice(CITY[r["area"]]) if r["area"] in CITY else None, **expect))
    # The slip shown in the demo and video. Not part of any score.
    t = dict(id="slip/demo", split="demo", layout=1, photo=False, wage_period="October 2026", designation="Security Guard", paid_days=26, overtime_hours=None, basic=14760, da=5000,
             retaining_allowance=None, overtime_pay=None, other_earnings=[{"name": "Washing Allowance", "amount": 250}], gross=20010, deductions=[{"name": "PF", "amount": 1800}, {"name": "ESI", "amount": 151}],
             total_deductions=1951, net=18059)
    cv2.imwrite(str(IMG / "demo.jpg"), draw(t, 1, 0)[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
    slips.append(t)
    dump = lambda p, xs: p.write_text("".join(json.dumps(x) + "\n" for x in xs), encoding="utf-8")
    dump(HERE / "slips.jsonl", slips)
    dump(ROOT / "data/cases/cases.jsonl", cases)
    print(len(slips), "slips,", len(cases), "cases", {k: sum(c["verdict"] == k for c in cases) for k in ("SHORT", "OK", "CANNOT_TELL")})


if __name__ == "__main__":
    build()
