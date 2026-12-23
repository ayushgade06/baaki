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
