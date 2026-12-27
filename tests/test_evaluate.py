"""The scorer must score: perfect readings give full marks, a planted misread is caught, no readings give no numbers."""
import pathlib, sys
import pytest
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import evaluate as E, fixture_readings
from baaki import patram

ORDER, RUNS = "central-2026-04", [(1, 15)]
rated = lambda rows: [r for r in rows if r["unit"] == "day"]


def test_perfect_readings_score_full_marks(monkeypatch):
    fixture_readings.install(monkeypatch)
    n, used, wrong, _ = E.rates(rated(E.outcomes(ORDER, RUNS, {"C2", "C3", "C4"})))
    assert used and wrong == 0 and set(n) == {"right"}
    rows, reads = E.slip_rows("test")
    assert reads and not [r for r in rows if r["result"] == "wrong"]


def test_planted_misread_is_wrong_as_read_and_not_after_the_checks(monkeypatch):
    fixture_readings.install(monkeypatch, {(ORDER, 11, "watch_unarmed", "any", "A"): (637, 371, 1003)})
    count = lambda use: E.rates(rated(E.outcomes(ORDER, RUNS, use)))[0]["wrong"]
    assert count(None) == 1 and count(set()) == 0 and count({"C2", "C3", "C4"}) == 0


def test_a_row_the_model_skipped_still_counts(monkeypatch):
    text = fixture_readings.install(monkeypatch)
    del text[f"{ORDER}/p11", "ORDER_TABLE", "bf16"]
    assert E.rates(E.outcomes(ORDER, RUNS, set()))[0]["missed"] > 0


def test_no_readings_no_numbers(monkeypatch):
    monkeypatch.setattr(patram, "recorded", lambda: {})
    with pytest.raises(SystemExit, match="nothing to score"):
        E.evaluate("test")


def test_receipt_amounts():
    assert E.rupiah("Rp 45.500") == E.rupiah("45,500.00") == "45500" and E.rupiah(None) is None and E.rupiah("60.000") == "60000"


def test_whole_report_runs_on_test_readings(monkeypatch):
    text = fixture_readings.install(monkeypatch)
    text["cord/000", "CORD_JSON", "bf16"] = dict(text='{"items": [{"name": "a", "price": "10.000"}], "total": "10,000"}', truth=dict(total="10.000", prices=["10,000"]))
    for r in text.values():
        r["seconds"] = 2.0
    r = E.evaluate("test")
    names = [t["title"] for t in r["tables"]]
    assert "Public benchmark: CORD-v2 test receipts" in names and "Cost of reading an order" in names and all(len(x) == len(t["columns"]) for t in r["tables"] for x in t["rows"])
    assert "# Results" in E.markdown(r)


def test_simpler_methods_get_credit_for_table_cells():
    from collections import Counter
    true = Counter({(637, 387, 1024): 1})
    assert E.seen(true, "637 + 387 = 1024") == E.seen(true, "<td>637</td><td>387</td><td>1024</td>") == 1
    assert E.seen(true, "<td>687</td><td>387</td><td>1024</td>") == E.seen(true, "637 12 387 1024") == E.seen(true, "637 387 10245") == 0
