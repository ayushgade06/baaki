"""Wage rules. Code decides the verdict; the model never does. All money is Decimal."""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_FLOOR, Decimal

SHORT, OK, CANNOT_TELL = "SHORT", "OK", "CANNOT_TELL"
ZERO = Decimal(0)


@dataclass
class Slip:
    paid_days: Decimal | None
    basic: Decimal | None
    da: Decimal = ZERO
    retaining: Decimal = ZERO
    excluded: Decimal = ZERO          # HRA, conveyance and other excluded earnings (not overtime pay)
    ot_hours: Decimal = ZERO
    ot_paid: Decimal = ZERO
    deductions: Decimal = ZERO


@dataclass
class Rate:
    total: Decimal
    unit: str = "day"                 # day | month | piece
    status: str = "PROVEN"
    divisor: Decimal = Decimal(26)    # monthly orders only, stored per order


@dataclass
class Verdict:
    verdict: str
    short_by: Decimal = ZERO
    due: Decimal | None = None
    paid: Decimal | None = None
    steps: list[str] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)


def fmt(x: Decimal) -> str:
    x = x.quantize(Decimal("0.01"))
    return str(int(x)) if x == int(x) else str(x)


def check(slip: Slip, rate: Rate | None, *, sphere_known: bool = True, category_known: bool = True,
          period_covered: bool = True) -> Verdict:
    reasons = []
    if not sphere_known:
        reasons.append("SPHERE_UNKNOWN")
    if not period_covered:
        reasons.append("NO_ORDER_FOR_PERIOD")
    if not category_known:
        reasons.append("CATEGORY_UNKNOWN")
    if not reasons and rate is None:
        reasons.append("NO_MATCHING_RATE")
    if rate is not None and rate.status == "UNREADABLE":
        reasons.append("RATE_UNREADABLE")
    if rate is not None and rate.unit == "piece":
        reasons.append("PIECE_RATE")
    if slip.paid_days is None:
        reasons.append("PAID_DAYS_MISSING")
    if slip.basic is None:
        reasons.append("BASIC_MISSING")
    if reasons:
        return Verdict(CANNOT_TELL, reasons=reasons)

    steps, flags = [], []
    daily = rate.total
    if rate.unit == "month":
        daily = rate.total / rate.divisor
        steps.append(f"{fmt(rate.total)} ÷ {fmt(rate.divisor)} = {fmt(daily)} a day")

    # s.2(y): basic + DA + retaining allowance; exclusions above half of all pay are added back.
    core = slip.basic + slip.da + slip.retaining
    remuneration = core + slip.excluded + slip.ot_paid
    added_back = max(ZERO, slip.excluded + slip.ot_paid - remuneration / 2)
    # Overtime pay added back is credited here and again below: that can only lower the claim.
    paid = core + added_back
    parts = " + ".join(fmt(x) for x in (slip.basic, slip.da, slip.retaining) if x) or "0"
    if added_back:
        steps.append(f"{parts} + {fmt(added_back)} added back = {fmt(paid)} counted as wages")
        flags.append("EXCLUSIONS_ADDED_BACK")
    elif "+" in parts:
        steps.append(f"{parts} = {fmt(paid)} counted as wages")

    due = daily * slip.paid_days
    steps.append(f"{fmt(daily)} × {fmt(slip.paid_days)} days = {fmt(due)} due")
    short = max(ZERO, due - paid)
    if short:
        steps.append(f"{fmt(due)} − {fmt(paid)} = {fmt(short)}")
    if slip.ot_hours:
        ot_due = 2 * daily / 8 * slip.ot_hours
        steps.append(f"2 × {fmt(daily)} ÷ 8 × {fmt(slip.ot_hours)} overtime hours = {fmt(ot_due)} due")
        ot_short = max(ZERO, ot_due - slip.ot_paid)
        if ot_short:
            steps.append(f"{fmt(ot_due)} − {fmt(slip.ot_paid)} overtime paid = {fmt(ot_short)}")
        short += ot_short

    wages = core + slip.excluded + slip.ot_paid
    if slip.deductions > wages / 2:
        flags.append("DEDUCTIONS_OVER_HALF")
    # s.2(y), second proviso: some allowances count for "payment of wages". If they would close the gap, say so.
    if 1 <= short <= slip.excluded:
        flags.append("ALLOWANCES_MAY_COUNT")
    # Floor to whole rupees: the verdict promises "at least", so rounding may never add a rupee.
    short = short.quantize(Decimal(1), rounding=ROUND_FLOOR)
    return Verdict(SHORT if short >= 1 else OK, short, due, paid, steps, flags)
