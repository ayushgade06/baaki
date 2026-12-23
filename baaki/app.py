"""HTTP layer. Payslips live in memory for 15 minutes at most and are never written or logged."""
from __future__ import annotations

import json
import logging
import os
import pathlib
import re
import secrets
import sqlite3
import threading
import time
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from functools import lru_cache
from typing import Annotated, Literal

import cv2
import numpy as np
from fastapi import FastAPI, File, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, ConfigDict, Field

from . import decoder, engine, patram, payslip, pipeline
from .orders import render

HERE = pathlib.Path(__file__).parent
DB = pathlib.Path(os.environ.get("BAAKI_DB", pipeline.DB))
MAX_BYTES, MAX_PAGES, JOB_TTL, CHECKS_PER_HOUR = 10 * 2**20, 3, 15 * 60, int(os.environ.get("BAAKI_CHECKS_PER_HOUR", 10))
log = logging.getLogger("baaki")
logging.basicConfig(level=logging.INFO, format="%(message)s")

app = FastAPI(title="Baaki", docs_url="/api/docs", redoc_url=None)
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
app.mount("/samples", StaticFiles(directory=pipeline.ROOT / "data" / "payslips" / "img"), name="samples")
pages = Jinja2Templates(directory=HERE / "templates")
MONTH_NAMES = dict(en="January February March April May June July August September October November December".split(),
              hi="जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split(),
              mr="जानेवारी फेब्रुवारी मार्च एप्रिल मे जून जुलै ऑगस्ट सप्टेंबर ऑक्टोबर नोव्हेंबर डिसेंबर".split())


def when(iso: str, lang: str) -> str:
    """2026-10 -> October 2026, 2026-10-01 -> 1 October 2026"""
    y, m, *d = iso.split("-")
    return " ".join([str(int(x)) for x in d] + [MONTH_NAMES[lang][int(m) - 1], y])


pages.env.globals["when"] = when
TEXT = json.loads((HERE / "static" / "text.json").read_text(encoding="utf-8"))

_jobs: dict[str, dict] = {}
_lock = threading.Lock()
_pool = ThreadPoolExecutor(2)                       # ponytail: in-process jobs, a real queue if there is ever more than one server
_hits: dict[str, deque] = defaultdict(deque)


class Problem(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message


@app.exception_handler(Problem)
def _problem(_, e: Problem):
    return JSONResponse({"error": {"code": e.code, "message": e.message}}, e.status)


@app.exception_handler(RequestValidationError)
def _invalid(_, e: RequestValidationError):
    where = ", ".join(sorted({".".join(str(x) for x in d["loc"][1:]) for d in e.errors()}))
    return JSONResponse({"error": {"code": "BAD_INPUT", "message": f"Check these values: {where}"}}, 400)


@app.middleware("http")
async def headers(request: Request, call_next):
    t = time.perf_counter()
    r = await call_next(request)
    r.headers.update({"X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY",
                      "Content-Security-Policy": "default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'"
                      if not request.url.path.startswith("/api/docs") else "default-src * 'unsafe-inline' data:"})
    if request.url.path.startswith("/api/"):
        r.headers["Cache-Control"] = r.headers.get("Cache-Control", "no-store")
        route = request.scope.get("route")
        log.info(json.dumps(dict(route=getattr(route, "path", "?"), status=r.status_code, ms=round(1000 * (time.perf_counter() - t)))))
    return r


def _limit(request: Request):
    now, q = time.time(), _hits[request.client.host if request.client else "?"]
    while q and now - q[0] > 3600:
        q.popleft()
    if len(q) >= CHECKS_PER_HOUR:
        raise Problem(429, "RATE_LIMIT", "That is the limit for one hour. You can still type the values in yourself.")
    q.append(now)


def db() -> sqlite3.Connection:
    if not DB.exists():
        raise Problem(503, "NO_ORDERS", "No wage order has been read yet.")
    con = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


@lru_cache(maxsize=1)
def geometry():
    return pipeline.geometry()


# ---------- uploads and jobs ----------

def decode_upload(data: bytes) -> np.ndarray:
    if len(data) > MAX_BYTES:
        raise Problem(413, "TOO_LARGE", "The file is larger than 10 MB. Try a photo instead of a scan.")
    if data[:5] == b"%PDF-":
        import pymupdf
        try:
            with pymupdf.open(stream=data, filetype="pdf") as doc:
                n = len(doc)
        except Exception:
            raise Problem(415, "WRONG_TYPE", "That PDF could not be opened.")
        if not 1 <= n <= MAX_PAGES:
            raise Problem(413, "TOO_MANY_PAGES", "Send a PDF of at most 3 pages.")
        return render(data, 1)
    if data[:8] == b"\x89PNG\r\n\x1a\n" or data[:3] == b"\xff\xd8\xff":
        # decoding to pixels applies the rotation flag and drops every other EXIF tag
        img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if img is not None and img.shape[0] * img.shape[1] <= 60_000_000:
            k = min(1.0, 2600 / max(img.shape[:2]))
            img = img if k == 1 else cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
            return img[:, :, ::-1].copy()
    raise Problem(415, "WRONG_TYPE", "Send a photo (JPG or PNG) or a PDF.")


def _start(fn) -> str:
    now, jid = time.time(), secrets.token_urlsafe(16)
    with _lock:
        for k in [k for k, j in _jobs.items() if now - j["at"] > JOB_TTL]:
            del _jobs[k]
        if len(_jobs) >= 200:
            raise Problem(503, "BUSY", "Too many checks are running. Try again in a minute.")
        _jobs[jid] = {"at": now, "state": "reading"}

    def run():
        try:
            out = {"state": "done", **fn()}
        except Problem as e:
            out = {"state": "error", "error": {"code": e.code, "message": e.message}}
        except patram.ReaderUnavailable:
            out = {"state": "error", "error": {"code": "READER_UNAVAILABLE", "message": "The reader is not running right now. You can type the values in yourself."}}
        except Exception as e:                      # the type only: a message could carry payslip text
            log.info(json.dumps(dict(job="failed", error=type(e).__name__)))
            out = {"state": "error", "error": {"code": "READ_FAILED", "message": "The page could not be read. Try another photo, or type the values in."}}
        with _lock:
            if jid in _jobs:
                _jobs[jid].update(out)
    _pool.submit(run)
    return jid


@app.post("/api/payslip", status_code=202)
def post_payslip(request: Request, file: Annotated[UploadFile, File()]):
    data = file.file.read(MAX_BYTES + 1)
    img, sample = decode_upload(data), patram.file_id(data)
    if not sample:
        _limit(request)

    def work():
        if not sample and (why := payslip.quality(img)):
            raise Problem(422, why, {"TOO_BLURRED": "The photo is blurred. Hold still, tap to focus and try again.", "TOO_DARK": "The photo is too dark. Move to better light.",
                                     "TOO_SMALL": "The photo is too small to read. Move closer."}[why])
        s = payslip.read(img, sample)
        if not s.is_slip:
            raise Problem(422, "NOT_A_PAYSLIP", "This does not look like a wage slip.")
        return {"fields": [dict(name=k, value=v, confident=s.confident.get(k, False)) for k, v in s.values.items()], "sums": s.sums}
    return {"job_id": _start(work)}


@app.post("/api/order-page", status_code=202)
def post_order_page(request: Request, file: Annotated[UploadFile, File()]):
    img = decode_upload(file.file.read(MAX_BYTES + 1))
    _limit(request)
    return {"job_id": _start(lambda: {"rows": pipeline.read_page(img)})}


@app.get("/api/jobs/{jid}")
def get_job(jid: str):
    with _lock:
        j = _jobs.get(jid)
        if not j or time.time() - j["at"] > JOB_TTL:
            raise Problem(404, "NO_JOB", "That check has expired. Start again.")
        return {k: v for k, v in j.items() if k != "at"}


# ---------- orders ----------

MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}


def parse_period(s: str | None) -> date | None:
    """'2026-10', 'October 2026', '01/10/2026 to 31/10/2026' -> first day of the month."""
    t = (s or "").lower()
    if m := re.search(r"\b(20\d\d)-(0[1-9]|1[0-2])\b", t):
        return date(int(m[1]), int(m[2]), 1)
    if m := re.search(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\W+(20\d\d)\b", t):
        return date(int(m[2]), MONTHS[m[1]], 1)
    if m := re.search(r"(?:\b\d{1,2}[/.\-])?\b(0?[1-9]|1[0-2])[/.\-](20\d\d)\b", t):
        return date(int(m[2]), int(m[1]), 1)
    return None


def _order(con, sphere: str, on: date | None):
    if not on:
        return None
    return con.execute("SELECT * FROM orders WHERE sphere=? AND effective_from<=? AND (effective_to IS NULL OR effective_to>=?) ORDER BY effective_from DESC",
                       (sphere, on.isoformat(), on.isoformat())).fetchone()


@app.get("/api/options")
def options(sphere: str = "central", period: str = ""):
    on = parse_period(period)
    con = db()
    row = _order(con, sphere, on)
    loaded = [dict(r) for r in con.execute("SELECT id,title,effective_from,effective_to,source_url FROM orders ORDER BY effective_from DESC")]
    if not row:
        return {"order": None, "loaded": loaded, "works": [], "cities": []}
    works = [dict(work=w, unit=u, categories=[c for (c,) in con.execute("SELECT DISTINCT category FROM rates WHERE order_id=? AND work=? ORDER BY id", (row["id"], w))])
             for w, u in con.execute("SELECT DISTINCT work, unit FROM rates WHERE order_id=?", (row["id"],))]
    return {"order": {k: row[k] for k in ("id", "title", "number", "effective_from", "effective_to", "source_url")}, "loaded": loaded, "works": works,
            "cities": [dict(c) for c in con.execute("SELECT city, area FROM areas WHERE order_id=? ORDER BY city", (row["id"],))]}


Amount = Annotated[Decimal, Field(ge=0, le=1_000_000, allow_inf_nan=False)]


class Fields(BaseModel):
    model_config = ConfigDict(extra="ignore")
    paid_days: Annotated[Decimal, Field(ge=0, le=31, allow_inf_nan=False)] | None = None
    overtime_hours: Annotated[Decimal, Field(ge=0, le=300, allow_inf_nan=False)] = Decimal(0)
    basic: Amount | None = None
    da: Amount = Decimal(0)
    retaining_allowance: Amount = Decimal(0)
    overtime_pay: Amount = Decimal(0)
    other_earnings: Amount = Decimal(0)
    total_deductions: Amount = Decimal(0)


class Check(BaseModel):
    fields: Fields
    period: str = Field(max_length=60)
    sphere: Literal["central", "state", "unknown"]
    work: str | None = Field(None, max_length=40)
    category: str | None = Field(None, max_length=40)
    area: Literal["A", "B", "C", "above", "below", "any"] | None = None


def _rate_json(r, order) -> dict:
    out = {k: r[k] for k in ("id", "basic", "allowance", "total", "status", "page", "unit", "work", "category", "area", "reason")}
    out["evidence"], out["reads"] = json.loads(r["evidence"] or "[]"), json.loads(r["raw_reads"] or "[]")
    out["crop"] = pipeline.highlight(r["crop_path"], r["box"], geometry()) if r["crop_path"] else None
    out["order"] = {k: order[k] for k in ("id", "title", "number", "effective_from", "effective_to", "source_url")}
    return out


def run_check(c: Check) -> dict:
    con, f, on = db(), c.fields, parse_period(c.period)
    order = _order(con, "central", on) if c.sphere == "central" else None
    rate = None
    if order and c.work:
        rate = con.execute("SELECT * FROM rates WHERE order_id=? AND work=? AND category IN (?, 'any') AND area IN (?, 'any')",
                           (order["id"], c.work, c.category or "", c.area or "")).fetchone()
    slip = engine.Slip(f.paid_days, f.basic, f.da, f.retaining_allowance, f.other_earnings, f.overtime_hours, f.overtime_pay, f.total_deductions)
    v = engine.check(slip, engine.Rate(Decimal(rate["total"] or 0), rate["unit"], rate["status"], Decimal(order["divisor"])) if rate else None,
                     sphere_known=c.sphere == "central", category_known=bool(c.sphere != "central" or not order or rate), period_covered=c.sphere != "central" or order is not None)
    if c.sphere == "state":
        v.reasons = ["STATE_NOT_LOADED"] + [r for r in v.reasons if r != "SPHERE_UNKNOWN"]
    n = lambda x: None if x is None else float(x) if x != int(x) else int(x)
    return dict(verdict=v.verdict, short_by=int(v.short_by), due=n(v.due), paid=n(v.paid), steps=v.steps, flags=v.flags, reasons=v.reasons,
                period=on.isoformat()[:7] if on else None, rate=_rate_json(rate, order) if rate else None)


@app.post("/api/check")
def post_check(c: Check):
    return run_check(c)


def _rate(rid: int):
    r = db().execute("SELECT * FROM rates WHERE id=?", (rid,)).fetchone()
    if not r or not r["crop_path"]:
        raise Problem(404, "NO_CROP", "There is no picture for this rate.")
    return r


@app.get("/api/rates/{rid}/table")
def get_table(rid: int):
    order, page, t = re.fullmatch(r"(.+)/p(\d+)/t(\d+)/r\d+", _rate(rid)["crop_path"]).groups()
    f = pipeline.ROOT / "data" / "crops" / f"{order}_p{page}_t{t}.png"
    if not f.exists():
        raise Problem(404, "NO_CROP", "There is no picture for this rate.")
    return Response(f.read_bytes(), media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})


@app.get("/api/rates/{rid}/crop")
def get_crop(rid: int):
    img = cv2.imdecode(np.frombuffer(get_table(rid).body, np.uint8), cv2.IMREAD_GRAYSCALE)
    r = _rate(rid)
    h = pipeline.highlight(r["crop_path"], r["box"], geometry())
    H = img.shape[0]
    c = img[max(0, int(H * h["top"] / 100) - 4):int(H * (h["top"] + h["height"]) / 100) + 4]
    return Response(cv2.imencode(".png", c)[1].tobytes(), media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})


# ---------- break a digit ----------

class Break(BaseModel):
    rate_id: int
    basic: Annotated[str, Field(pattern=r"^\d{1,5}$")]
    allowance: Annotated[str, Field(pattern=r"^\d{1,5}$")]
    total: Annotated[str, Field(pattern=r"^\d{1,5}$")]
    use_elsewhere: bool = True


@app.get("/api/break")
def break_choices():
    """Proven rates a visitor may misread on purpose."""
    con = db()
    q = """SELECT r.id, r.work, r.category, r.area, r.basic, r.allowance, r.total, r.page, o.title,
           (SELECT COUNT(*) FROM rates s WHERE s.order_id=r.order_id AND s.total=r.total AND s.basic=r.basic AND s.id<>r.id AND s.status<>'UNREADABLE') AS copies
           FROM rates r JOIN orders o ON o.id=r.order_id WHERE r.status='PROVEN' AND r.unit='day' AND r.crop_path IS NOT NULL ORDER BY o.effective_from DESC, r.id"""
    return [dict(r) for r in con.execute(q)]


@app.post("/api/break")
def break_digit(b: Break):
    """Runs the real decoder on a deliberate misread. The other rates are the ones Patram read."""
    con, r = db(), _rate(b.rate_id)
    rest = con.execute("SELECT * FROM rates WHERE order_id=? AND id<>? AND status<>'UNREADABLE'", (r["order_id"], r["id"])).fetchall() if b.use_elsewhere else []
    s = lambda x: tuple(str(x[k]) for k in ("basic", "allowance", "total"))
    cells = [decoder.Cell("broken", [(b.basic, b.allowance, b.total)], source="broken", reread=s(r))]
    cells += [decoder.Cell(str(x["id"]), [s(x)], source=str(x["id"])) for x in rest]
    d = decoder.decode(cells, pipeline.costs())[0]
    copies = [dict(id=x["id"], work=x["work"], category=x["category"], area=x["area"], page=x["page"]) for x in rest if d.value and s(x) == tuple(map(str, d.value))]
    return dict(status=d.status, value=d.value, options=d.options[:60], option_count=len(d.options), evidence=d.evidence, reason=d.reason, copies=copies[:6])


# ---------- letter ----------

class Letter(BaseModel):
    check: Check
    lang: Literal["en", "hi", "mr"] = "en"


@app.post("/api/letter", response_class=HTMLResponse)
def letter(request: Request, body: Letter):
    r = run_check(body.check)
    if r["verdict"] != "SHORT":
        raise Problem(400, "NOTHING_TO_CLAIM", "There is no shortfall to write about.")
    return pages.TemplateResponse(request, "letter.html", dict(r=r, c=body.check, t=TEXT[body.lang], lang=body.lang))


# ---------- pages ----------

def results() -> dict | None:
    f = pipeline.ROOT / "results" / "results.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return pages.TemplateResponse(request, "index.html", dict(results=results(), live=patram.backend() != "cache", orders=DB.exists()))


@app.get("/healthz")
def healthz():
    return {"ok": DB.exists(), "gpu": patram.ready(), "backend": patram.backend()}
