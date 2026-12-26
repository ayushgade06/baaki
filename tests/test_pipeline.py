import json, pathlib, sqlite3, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import fixture_readings
from baaki import pipeline


def rows(db, q, *a):
    con = sqlite3.connect(db); con.row_factory = sqlite3.Row
    return [dict(r) for r in con.execute(q, a)]


def test_pdf_reads_to_database(monkeypatch, tmp_path):
    fixture_readings.install(monkeypatch)
    pipeline.publish(tmp_path / "x.sqlite")
    got = rows(tmp_path / "x.sqlite", "SELECT * FROM rates")
    assert len(got) == 3 * 44 and {r["status"] for r in got} == {"PROVEN"}         # 12+8+12+3+3+3+3 rates an order
    want = {(l["order"], l["work"], l["category"], l["area"]): l["total"] for l in map(json.loads, open(pipeline.ROOT / "data/labels/central.jsonl", encoding="utf-8"))}
    assert all(want[r["order_id"], r["work"], r["category"], r["area"]] == r["total"] for r in got)
    assert all(r["crop_path"] for r in got)
    guard = rows(tmp_path / "x.sqlite", "SELECT * FROM rates WHERE order_id='central-2026-10' AND work='watch_unarmed' AND area='A'")[0]
    assert (guard["basic"], guard["allowance"], guard["total"], guard["page"]) == (637, 387, 1024, 11)


def test_misread_digit_is_repaired_by_the_rest_of_the_order(monkeypatch, tmp_path):
    # April 2026 has no Hindi half, so only the allowance table and the same rate elsewhere can help
    k = ("central-2026-04", 11, "watch_unarmed", "any", "A")
    fixture_readings.install(monkeypatch, {k: (637, 371, 1003)})
    pipeline.publish(tmp_path / "x.sqlite")
    r = rows(tmp_path / "x.sqlite", "SELECT * FROM rates WHERE order_id=? AND work=? AND area=?", k[0], k[2], k[4])[0]
    assert (r["status"], r["total"]) == ("REPAIRED", 1008) and "C4" in r["evidence"]


def test_a_rate_nothing_can_settle_is_refused(monkeypatch, tmp_path):
    k = ("central-2026-04", 1, "agriculture", "highly_skilled", "B")                  # printed once: 408+238 and 407+238 both fit
    fixture_readings.install(monkeypatch, {k: (407, 238, 646)})
    pipeline.publish(tmp_path / "x.sqlite")
    r = rows(tmp_path / "x.sqlite", "SELECT * FROM rates WHERE order_id=? AND work=? AND category=? AND area=?", k[0], *k[2:])[0]
    assert r["status"] == "UNREADABLE" and r["total"] is None and r["reason"]


def test_unnamed_tables_follow_the_schedule_or_stay_unnamed():
    from baaki.pipeline import _place
    assert _place("ABC", None) == "agriculture" and _place("depth", "agriculture") == "mines"
    assert _place("ABC", "mines") == "construction" and _place("area", "construction") == "loading"
    assert _place("area", "mines") is None and _place("area", None) is None and _place(None, "mines") is None
