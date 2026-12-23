"""The engine against 40 answers fixed by construction (data/payslips/make_payslips.py never imports it)."""
import json, pathlib
from decimal import Decimal as D
from baaki.engine import Rate, Slip, check

ROOT = pathlib.Path(__file__).parents[1]
load = lambda p: [json.loads(x) for x in open(ROOT / p, encoding="utf-8")]


def test_true_fields_give_every_expected_answer():
    slips = {s["id"]: s for s in load("data/payslips/slips.jsonl")}
    rates = {(r["order"], r["work"], r["category"], r["area"]): r for r in load("data/labels/central.jsonl")}
    year = {"May 2026": "central-2026-04", "August 2026": "central-2026-04", "October 2026": "central-2026-10", "November 2026": "central-2026-10"}
    for c in load("data/cases/cases.jsonl"):
        s, order = slips[c["slip"]], year.get(slips[c["slip"]]["wage_period"])
        r = rates.get((order, c["work"], c["category"], c["area"]))
        n = lambda k: D(s[k] or 0)
        v = check(Slip(None if s["paid_days"] is None else n("paid_days"), n("basic"), n("da"), excluded=D(sum(x["amount"] for x in s["other_earnings"])),
                       ot_hours=n("overtime_hours"), ot_paid=n("overtime_pay"), deductions=n("total_deductions")),
                  Rate(D(r["total"]), r["unit"]) if r else None, sphere_known=c["sphere"] is not None,
                  category_known=c["category"] is not None, period_covered=order is not None)
        assert (v.verdict, v.short_by) == (c["verdict"], c["short_by"]), c
        assert c.get("reason") is None or c["reason"] in v.reasons, (c, v.reasons)
