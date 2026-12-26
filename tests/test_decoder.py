import random

import pytest
from baaki.decoder import Cell, PROVEN, REPAIRED, UNREADABLE, decode

R = ("637", "387", "1024")


def one(c, others=(), **k):
    return decode([c, *others], **k)[0]


def test_clean_row_is_proven():
    assert one(Cell("x", [R])).status == PROVEN


def test_broken_sum_alone_is_never_repaired():
    d = one(Cell("x", [("637", "387", "1026")], reread=R))
    assert d.status == UNREADABLE
    assert {(639, 387, 1026), (637, 389, 1026), (637, 387, 1024)} <= set(d.options)


def test_repeated_rate_plus_reread_repairs():
    other = Cell("y", [R], source="p11")
    bad = Cell("x", [("637", "387", "1026")], source="p5", reread=R)
    d = one(bad, [other])
    assert (d.status, d.value) == (REPAIRED, (637, 387, 1024)) and "C4" in d.evidence
    bad.reread = None
    assert one(bad, [other]).status == UNREADABLE


def test_a_copy_with_a_broken_sum_is_not_evidence():
    bad = Cell("x", [("637", "387", "1026")], source="p5", reread=R)
    assert one(bad, [Cell("y", [("637", "387", "1027")], source="p11")]).status == UNREADABLE


def test_same_place_is_not_independent():
    bad = Cell("x", [("637", "387", "1026")], source="p5", reread=R)
    assert one(bad, [Cell("y", [R], source="p5")]).status == UNREADABLE


def test_allowance_table_vetoes_a_lucky_sum():
    # basic and total misread together still add up; the allowance table catches a shifted allowance
    assert one(Cell("x", [("637", "367", "1004")], allowance_table=["387"])).status == UNREADABLE


def test_unreadable_when_a_number_is_missing():
    assert one(Cell("x", [("637", None, "1024")])).status == UNREADABLE


def test_group_allowance_needs_seventy_percent():
    good = [Cell(f"g{i}", [(str(9000 + i), "8540", str(17540 + i))], group="g", source=f"r{i}") for i in range(4)]
    bad = Cell("b", [("9100", "8540", "17649")], group="g", source="rb", reread=("9100", "8540", "17640"))
    # 17649 is one digit from 17640, but 9109 also fits with the same allowance: refuse
    assert one(bad, good).status == UNREADABLE
    bad = Cell("b", [("9100", "8640", "17640")], group="g", source="rb", reread=("9100", "8540", "17640"))
    assert one(bad, good).status == REPAIRED


@pytest.mark.parametrize("seed", range(4))   # 4 x 2,500 rows, so the parts can run in parallel
def test_property_corruptions_with_and_without_a_copy(seed):
    rng = random.Random(seed)
    wrong = repaired = accepted_wrong_c1 = 0
    for _ in range(2_500):
        b, a = rng.randint(300, 2200), rng.randint(170, 1300)
        true = (b, a, b + a)
        s = [str(x) for x in true]
        f = rng.randrange(3)
        i = rng.randrange(len(s[f]))
        s[f] = s[f][:i] + rng.choice([x for x in "0123456789" if x != s[f][i]]) + s[f][i + 1:]
        good = tuple(str(x) for x in true)
        bad = Cell("x", [tuple(s)], source="p1", reread=good)
        accepted_wrong_c1 += one(bad).status == REPAIRED
        d = one(bad, [Cell("y", [good], source="p2")])
        repaired += d.status == REPAIRED
        wrong += d.status == REPAIRED and d.value != true
    assert accepted_wrong_c1 == 0
    assert wrong / 2_500 <= 0.005 and repaired / 2_500 > 0.9


def test_a_repeated_rate_never_outranks_a_simpler_fix():
    good = [Cell(f"g{i}", [(str(9000 + i), "8540", str(17540 + i))], group="g", source=f"r{i}") for i in range(4)]
    bad = Cell("b", [("9100", "8640", "17640")], group="g", source="rb", reread=("9100", "8540", "17640"))
    assert one(bad, good).value == (9100, 8540, 17640)      # not (9000, 8540, 17540), printed elsewhere but three edits away


def test_missing_allowance_comes_only_from_its_own_table():
    from baaki import decoder as d
    ask = lambda table: d.decode([d.Cell("x", [("637", None, "981")], allowance_table=table)])[0]
    assert ask(["344"]).value == (637, 344, 981) and "C2" in ask(["344"]).evidence
    assert ask([]).value is None and ask(["314"]).value is None
