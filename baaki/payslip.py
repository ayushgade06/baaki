"""Payslip reader: two different reads, then agreement and arithmetic decide what is trusted.
Nothing here writes to disk or logs a value."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from decimal import Decimal

import cv2
import numpy as np

from . import patram
from .digits import ascii_digits, money

AMOUNTS = ("paid_days", "overtime_hours", "basic", "da", "retaining_allowance", "overtime_pay", "gross", "total_deductions", "net")
REQUIRED = ("wage_period", "paid_days", "basic", "gross", "net")

_IDENTITY = re.compile(
    r"(?<![\d.,])\d{9,18}(?![\d.,])"                       # bank, UAN, Aadhaar and phone length numbers
    r"|\b\d{4}[ -]\d{4}[ -]\d{4}\b"                        # spaced Aadhaar style
    r"|\b[A-Z]{5}\d{4}[A-Z]\b"                             # PAN style
    r"|\b[A-Z]{4}0[A-Z0-9]{6}\b"                           # IFSC style
    r"|\b[A-Z]{2}/?[A-Z]{3}/?\d{5,7}/?\d{3}/?\d{1,7}\b")   # PF member id
_ID_LABEL = re.compile(r"^\W*(employee\s*(name|no|code|id)|emp\.?\s*(name|no|code|id)|name|father|bank|a/?c|account|ifsc|uan|"
                       r"pf\s*(no|number|a/?c)|esic?\s*(no|number|ip)|ip\s*no|aadhaar|pan)\b", re.I)


def scrub(text: str) -> str:
    """Drop lines and cells that carry identity data, whatever the model chose to include."""
    lines = []
    for ln in text.splitlines():
        if _ID_LABEL.match(ln.strip("| *")):
            continue
        lines.append(_IDENTITY.sub("[removed]", ln))
    return "\n".join(lines)


def quality(img: np.ndarray) -> str | None:
    """A reason to ask for another photo before the model sees it, or None."""
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    if min(g.shape) < 500:
        return "TOO_SMALL"
    g = cv2.resize(g, None, fx=1000 / max(g.shape), fy=1000 / max(g.shape), interpolation=cv2.INTER_AREA)
    if g.mean() < 45:
        return "TOO_DARK"
    # ponytail: one global sharpness number; per-region sharpness if real photos show false alarms
    return "TOO_BLURRED" if cv2.Laplacian(g, cv2.CV_64F).var() < 60 else None


@dataclass
class Slip:
    is_slip: bool
    values: dict = field(default_factory=dict)          # name -> str | list, exactly as read
    confident: dict = field(default_factory=dict)       # name -> bool
    sums: dict = field(default_factory=dict)            # which printed sums held


def parse_json(text: str) -> dict | None:
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None
    try:
        v = json.loads(m.group())
    except ValueError:
        try:
            v = json.loads(re.sub(r",\s*([}\]])", r"\1", m.group()))
        except ValueError:
            return None
    return v if isinstance(v, dict) else None


_LABELS = [
    ("total_deductions", r"total\s*deduction|कुल\s*कटौ"), ("gross", r"gross|total\s*(earning|wages)|सकल"),
    ("net", r"\bnet\b|take\s*home|शुद्ध"), ("overtime_hours", r"(over\s*time|\bot)\W*(hours|hrs)"),
    ("overtime_pay", r"over\s*time|\bot\b"), ("retaining_allowance", r"retaining"),
    ("paid_days", r"(paid|payable|worked|present|working)\s*days|days\s*(paid|worked|present|payable)|attendance"),
    ("basic", r"\bbasic\b|मूल"), ("da", r"\bd\.?\s?a\b\.?|dearness|\bvda\b|महंगाई"),
]
_CUTS = r"deduct|\b(e?pf|esic?|lwf|tds)\b|provident|insurance|\btax\b|advance|loan|\bfine|recover|कटौ"


def parse_md(text: str) -> dict:
    """Label/amount pairs from the Markdown read. A row may hold an earning and a deduction side by side."""
    out: dict = {}
    lines, head = [], None
    for ln in ascii_digits(text or "").splitlines():        # a wide slip: names in one row, amounts in the next
        row = [c.strip(" *_:₹") for c in ln.strip().strip("|").split("|")]
        if head and len(row) == len(head) and sum(money(c) is not None for c in row) >= 3:
            lines += [f"{k} | {v}" for k, v in zip(head, row)]
            continue
        lines.append(ln)
        if len(row) >= 4 and all(money(c) is None for c in row) and any(re.search("[^ :-]", c) for c in row):
            head = row
        elif re.search("[^ |:-]", ln):
            head = None
    for ln in lines:
        cells = [c.strip(" *_:₹") for c in re.split(r"\||\t|:\s", ln.strip().strip("|")) if c.strip(" *_:-")]
        for a, b in zip(cells, cells[1:]):
            if money(a) is None and money(b) is not None:
                name = next((k for k, p in _LABELS if re.search(p, a, re.I)), None)
                if name and name not in out:
                    out[name] = b
                elif not name and not re.search(_CUTS, a, re.I):
                    out.setdefault("other", []).append({"name": re.sub(r"^\d+\.\s*", "", a)[:60], "amount": b})
    return out


def _items(v) -> list[dict]:
    if not isinstance(v, list):
        return []
    return [{"name": str(x.get("name") or "")[:60], "amount": x.get("amount")} for x in v if isinstance(x, dict)]


def reconcile(js: dict | None, md: dict) -> Slip:
    js = dict(js or {})
    # The JSON read sometimes files a washing or travel allowance under DA or retaining allowance, which would
    # wrongly count towards the minimum wage. The Markdown read keeps the printed name, so the name wins.
    for k in ("da", "retaining_allowance"):
        a = money(js.get(k))
        if a is not None and k not in md and any(money(x["amount"]) == a for x in md.get("other", [])):
            js[k] = None
    s = Slip(is_slip=js.get("is_wage_slip") is not False)
    for k in AMOUNTS:
        a, b = money(js.get(k)), money(md.get(k))
        v = a if a is not None else b
        s.values[k] = str(v) if v is not None else None
        s.confident[k] = a is not None and a == b
    for k in ("wage_period", "designation"):
        v = js.get(k)
        s.values[k] = scrub(str(v)).strip()[:80] or None if v else None
        s.confident[k] = bool(s.values[k])
    s.values["other_earnings"], s.values["deductions"] = _items(js.get("other_earnings")), _items(js.get("deductions"))

    m = lambda k: money(s.values[k])
    cuts = [money(x["amount"]) for x in s.values["deductions"]]

    def total(items):
        others = [money(x["amount"]) for x in items]
        if m("basic") is None or None in others:
            return None
        return m("basic") + sum((m(k) or Decimal(0) for k in ("da", "retaining_allowance", "overtime_pay")), Decimal(0)) + sum(others, Decimal(0))

    # The JSON read often leaves other_earnings empty although the Markdown read lists them.
    # Those lines are used only when they make the earnings add up to the printed gross.
    cut_names = {x["name"].lower() for x in s.values["deductions"]}
    extra = [x for x in md.get("other", []) if x["name"].lower() not in cut_names]
    if extra and m("gross") is not None and total(s.values["other_earnings"]) != m("gross") == total(extra):
        s.values["other_earnings"] = extra
    earn = total(s.values["other_earnings"])
    ded = m("total_deductions") if m("total_deductions") is not None else (sum(cuts, Decimal(0)) if cuts and None not in cuts else None)
    s.sums["earnings"] = earn is not None and earn == m("gross")
    s.sums["net"] = None not in (m("gross"), m("net"), ded) and m("gross") - ded == m("net")
    if not s.sums["earnings"]:
        for k in ("basic", "da", "retaining_allowance", "overtime_pay", "gross"):
            s.confident[k] = False
    else:                                   # an absent optional line is settled by the sum
        for k in ("da", "retaining_allowance", "overtime_pay"):
            s.confident[k] = s.confident[k] or m(k) is None
    if not s.sums["net"]:
        s.confident["net"] = s.confident["total_deductions"] = False
    elif s.confident["gross"] and s.confident["total_deductions"]:
        s.confident["net"] = True               # read once, but gross minus deductions gives the same amount
    if m("overtime_hours") is None and m("overtime_pay") is None:
        s.confident["overtime_hours"] = True
    if not any(m(k) is not None for k in ("basic", "gross", "net")):
        s.is_slip = False
    return s


def read(img: np.ndarray | None, id: str | None = None, dtype: str = "bf16") -> Slip:
    js = parse_json(patram.read(img, "SLIP_JSON", id, dtype))
    md = parse_md(scrub(patram.read(img, "SLIP_MD", id, dtype)))
    return reconcile(js, md)
