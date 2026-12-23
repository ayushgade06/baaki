from decimal import Decimal as D
import pytest
from baaki.engine import Rate, Slip, check

DAY = Rate(D(1024))
S = lambda **k: Slip(**{"paid_days": D(26), "basic": D(19760), **k})

CASES = [  # slip, rate, verdict, short_by
    (S(), DAY, "SHORT", 6864),                                       # worked example
    (S(basic=D(26624)), DAY, "OK", 0),
    (S(basic=D(26623)), DAY, "SHORT", 1),
    (S(basic=D("26623.50")), DAY, "OK", 0),                          # under a rupee is not a claim
    (S(basic=D(30000)), DAY, "OK", 0),
    (S(basic=D(16562), da=D(10062)), DAY, "OK", 0),                  # basic + DA
    (S(basic=D(10000), da=D(5000), retaining=D(4760)), DAY, "SHORT", 6864),
    (S(paid_days=D(0), basic=D(0)), DAY, "OK", 0),
    (S(paid_days=D("0.5"), basic=D(512)), DAY, "OK", 0),
    (S(paid_days=D("12.5"), basic=D(12000)), DAY, "SHORT", 800),     # half day, mid-month joining
    (S(paid_days=D(10), basic=D(10240)), DAY, "OK", 0),
    (S(excluded=D(5000)), DAY, "SHORT", 6864),                       # HRA under half: excluded
    (S(basic=D(10000), excluded=D(20000)), DAY, "SHORT", 11624),     # 5,000 added back
    (S(basic=D(10000), excluded=D(10000)), DAY, "SHORT", 16624),     # exactly half: nothing back
    (S(basic=D(0), excluded=D(60000)), DAY, "OK", 0),                # 30,000 added back
    (S(basic=D(26624), ot_hours=D(10), ot_paid=D(2560)), DAY, "OK", 0),
    (S(basic=D(26624), ot_hours=D(10)), DAY, "SHORT", 2560),
    (S(basic=D(26624), ot_hours=D(10), ot_paid=D(1280)), DAY, "SHORT", 1280),
    (S(ot_hours=D(8), ot_paid=D(0)), DAY, "SHORT", 6864 + 2048),
    (S(basic=D(40000), ot_hours=D(10)), DAY, "SHORT", 2560),         # good basic never hides overtime
    (S(basic=D(15000)), Rate(D(19392), unit="month"), "SHORT", 4392),
    (S(basic=D(19392)), Rate(D(19392), unit="month"), "OK", 0),
    (S(paid_days=D(13), basic=D(9696)), Rate(D(19392), unit="month"), "OK", 0),
    (S(paid_days=D(20), basic=D(14916)), Rate(D(19392), unit="month"), "OK", 0),   # 14,916.92
    (S(paid_days=D(30), basic=D(15000)), Rate(D(15000), unit="month", divisor=D(30)), "OK", 0),
    (S(), Rate(D(1024), status="REPAIRED"), "SHORT", 6864),
    (S(), Rate(D(1024), status="UNREADABLE"), "CANNOT_TELL", 0),
    (S(), Rate(D(569), unit="piece"), "CANNOT_TELL", 0),
    (S(paid_days=None), DAY, "CANNOT_TELL", 0),
    (S(basic=None), DAY, "CANNOT_TELL", 0),
    (S(), None, "CANNOT_TELL", 0),
]


@pytest.mark.parametrize("slip,rate,verdict,short", CASES)
def test_table(slip, rate, verdict, short):
    v = check(slip, rate)
    assert (v.verdict, v.short_by) == (verdict, short)
    assert v.reasons if verdict == "CANNOT_TELL" else v.steps


@pytest.mark.parametrize("kw,reason", [
    ({"sphere_known": False}, "SPHERE_UNKNOWN"), ({"category_known": False}, "CATEGORY_UNKNOWN"),
    ({"period_covered": False}, "NO_ORDER_FOR_PERIOD")])
def test_unknown_context_never_accuses(kw, reason):
    v = check(S(), DAY, **kw)
    assert v.verdict == "CANNOT_TELL" and reason in v.reasons


def test_deduction_flag():
    assert "DEDUCTIONS_OVER_HALF" in check(S(deductions=D(9881)), DAY).flags
    assert not check(S(deductions=D(9880)), DAY).flags


def test_raising_pay_never_raises_the_shortfall():
    for k in ("basic", "da", "excluded", "ot_paid"):
        last = None
        for x in range(0, 60001, 500):
            v = check(S(**{"basic": D(8000), "ot_hours": D(12), k: D(x)}), DAY).short_by
            assert last is None or v <= last, (k, x)
            last = v


def test_says_when_other_allowances_could_close_the_gap():
    assert "ALLOWANCES_MAY_COUNT" in check(S(excluded=D(7000)), DAY).flags
    assert "ALLOWANCES_MAY_COUNT" not in check(S(excluded=D(5000)), DAY).flags
    assert "ALLOWANCES_MAY_COUNT" not in check(S(basic=D(26624), excluded=D(5000)), DAY).flags
