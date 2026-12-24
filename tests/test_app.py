import io, json, pathlib, sys, time
import cv2, numpy as np, pytest
from fastapi.testclient import TestClient
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import fixture_readings
from baaki import app as A, pipeline

GUARD = dict(fields=dict(paid_days=26, basic="19760"), period="2026-10", sphere="central", work="watch_unarmed", area="A")
IMG = pipeline.ROOT / "data/payslips/img"


@pytest.fixture(scope="session")
def built(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "t.sqlite"
    with pytest.MonkeyPatch.context() as m:
        fixture_readings.install(m)
        pipeline.publish(db)
        pipeline.write_crops(db)
    return db


@pytest.fixture()
def web(monkeypatch, built):
    fixture_readings.install(monkeypatch)
    monkeypatch.setattr(A, "DB", built)                  # the app only ever opens it read-only
    monkeypatch.setattr(A, "_jobs", {})
    monkeypatch.setattr(A, "_hits", A.defaultdict(A.deque))
    return TestClient(A.app)


def wait(web, r):
    assert r.status_code == 202, r.text
    for _ in range(100):
        j = web.get("/api/jobs/" + r.json()["job_id"]).json()
        if j["state"] != "reading":
            return j
        time.sleep(.02)
    raise AssertionError("job never finished")


def test_worked_example(web):
    r = web.post("/api/check", json=GUARD).json()
    assert (r["verdict"], r["short_by"], r["due"], r["paid"]) == ("SHORT", 6864, 26624, 19760)
    assert r["rate"]["total"] == 1024 and r["rate"]["page"] == 11 and "1024 × 26 days = 26624 due" in r["steps"]
    assert web.get(f"/api/rates/{r['rate']['id']}/table").headers["content-type"] == "image/png"
    assert web.get(f"/api/rates/{r['rate']['id']}/crop").status_code == 200


@pytest.mark.parametrize("change,reason", [
    (dict(sphere="unknown"), "SPHERE_UNKNOWN"), (dict(sphere="state"), "STATE_NOT_LOADED"), (dict(period="2024-02"), "NO_ORDER_FOR_PERIOD"),
    (dict(work=None), "CATEGORY_UNKNOWN"), (dict(work="construction"), "CATEGORY_UNKNOWN"), (dict(fields=dict(basic=1)), "PAID_DAYS_MISSING"),
    (dict(fields=dict(paid_days=26)), "BASIC_MISSING")])
def test_never_accuses_without_the_facts(web, change, reason):
    r = web.post("/api/check", json=GUARD | change).json()
    assert r["verdict"] == "CANNOT_TELL" and r["short_by"] == 0 and reason in r["reasons"]


@pytest.mark.parametrize("fields", [dict(paid_days=32), dict(basic=-1), dict(basic=1_000_001), dict(basic="NaN"), dict(overtime_hours=301)])
def test_out_of_range_values_are_refused(web, fields):
    r = web.post("/api/check", json=GUARD | dict(fields=fields))
    assert r.status_code == 400 and r.json()["error"]["code"] == "BAD_INPUT"


def test_sample_slip_reads_without_identity(web):
    j = wait(web, web.post("/api/payslip", files={"file": (IMG / "demo.jpg").read_bytes()}))
    got = {f["name"]: f for f in j["fields"]}
    assert got["basic"]["value"] == "14760.00" and got["basic"]["confident"] and got["paid_days"]["value"] == "26"
    assert "Kamgar" not in json.dumps(j) and "SAMPLE" not in json.dumps(j)


def png(img):
    return cv2.imencode(".png", img)[1].tobytes()


def test_uploads(web):
    up = lambda b: web.post("/api/payslip", files={"file": b})
    assert up(b"GIF89a....").status_code == 415 and up(b"").status_code == 415
    assert up(b"\xff\xd8\xff" + b"0" * (10 * 2**20 + 5)).status_code == 413
    assert up(b"%PDF-1.4 broken").status_code == 415
    blurred = np.full((1200, 900, 3), 200, np.uint8)
    assert wait(web, up(png(blurred)))["error"]["code"] == "TOO_BLURRED"
    sharp = np.random.default_rng(0).integers(0, 255, (1200, 900, 3), np.uint8)
    assert wait(web, up(png(sharp)))["error"]["code"] == "READER_UNAVAILABLE"       # says so, never invents a reading


def test_rate_limit_and_expiry(web):
    img = png(np.full((1200, 900, 3), 200, np.uint8))
    codes = [web.post("/api/payslip", files={"file": img}).status_code for _ in range(A.CHECKS_PER_HOUR + 1)]
    assert codes[-1] == 429 and set(codes[:-1]) == {202}
    jid = next(iter(A._jobs)); A._jobs[jid]["at"] -= A.JOB_TTL + 1
    assert web.get("/api/jobs/" + jid).status_code == 404


def test_nothing_from_a_slip_is_logged(web, caplog):
    with caplog.at_level("INFO"):
        wait(web, web.post("/api/payslip", files={"file": (IMG / "demo.jpg").read_bytes()}))
        web.post("/api/check", json=GUARD)
    assert "19760" not in caplog.text and "14760" not in caplog.text


def test_break_a_digit_runs_the_real_decoder(web):
    rid = next(x["id"] for x in web.get("/api/break").json() if x["total"] == 1024)
    q = dict(rate_id=rid, basic="637", allowance="387", total="1026")
    r = web.post("/api/break", json=q).json()
    assert (r["status"], r["value"]) == ("REPAIRED", [637, 387, 1024]) and r["copies"] and [637, 389, 1026] in r["options"]
    assert web.post("/api/break", json=q | dict(use_elsewhere=False)).json()["status"] == "UNREADABLE"


@pytest.mark.parametrize("lang,word", [("en", "₹6,864"), ("hi", "मजदूरी संहिता"), ("mr", "वेतन संहिता")])
def test_letter(web, lang, word):
    r = web.post("/api/letter", json=dict(check=GUARD, lang=lang))
    assert "2026-10" not in r.text.split('class="soft"')[0] and A.when("2026-10-01", lang) in r.text
    assert r.status_code == 200 and word in r.text and "₹6,864" in r.text and "637 + 387 = 1024" in r.text and "{" not in r.text
    assert web.post("/api/letter", json=dict(check=GUARD | dict(sphere="unknown"))).status_code == 400


def test_all_languages_have_every_key():
    keys = [set(A.TEXT[x]) for x in ("en", "hi", "mr")]
    assert keys[0] == keys[1] == keys[2]


@pytest.mark.parametrize("s,want", [("October 2026", "2026-10-01"), ("2026-10", "2026-10-01"), ("01/10/2026 to 31/10/2026", "2026-10-01"), ("Oct-2026", "2026-10-01"), ("someday", None), (None, None)])
def test_periods(s, want):
    d = A.parse_period(s)
    assert (d and d.isoformat()) == want


def test_fresh_clone_says_that_no_order_was_read(monkeypatch, tmp_path):
    monkeypatch.setattr(A, "DB", tmp_path / "none.sqlite")
    w = TestClient(A.app)
    assert 'data-orders="0"' in w.get("/").text and w.get("/healthz").json()["ok"] is False
    r = w.post("/api/check", json=GUARD)
    assert r.status_code == 503 and r.json()["error"]["code"] == "NO_ORDERS"


def test_recorded_reading_is_used_before_waking_a_gpu(monkeypatch):
    from baaki import patram
    monkeypatch.setenv("BAAKI_BACKEND", "transformers")
    monkeypatch.setattr(patram, "recorded", lambda: {("slip/demo", "SLIP_MD", "bf16"): {"text": "recorded"}})
    monkeypatch.setattr(patram, "_transformers", lambda img, prompt: "live")
    assert patram.read(None, "SLIP_MD", "slip/demo") == "recorded"
    assert patram.read(None, "SLIP_MD") == "live"
