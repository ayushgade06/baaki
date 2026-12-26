"""Readings -> cells -> decisions -> SQLite. The only place where an order's reads meet."""
from __future__ import annotations

import json
import pathlib
import re
import sqlite3
from dataclasses import dataclass, field

from . import decoder as d
from . import orders as o
from . import patram
from .digits import whole

ROOT = pathlib.Path(__file__).parents[1]
MANIFEST = ROOT / "data" / "orders" / "manifest.json"
DB = ROOT / "data" / "baaki.sqlite"
Key = tuple[str, str, str]                                      # work, category, area


@dataclass
class Printed:
    """Where one cell is printed, and what each read said."""
    key: Key
    page: int
    table: int                                                  # ruled table on the page, -1 if none matched
    row: int                                                    # ruled row in that table
    col: int                                                    # nth sum in the row
    cols: int
    cell: d.Cell


@dataclass
class PageReport:
    page: int
    tables: int = 0
    rows: int = 0
    unread: list[str] = field(default_factory=list)


_STONE = [("stone_1.0_1.5in", r"^\W*(\(?i\)?)?\W*1\.0"), ("stone_1.5_3.0in", r"1\.5.*3\.0"), ("stone_3.0_5.0in", r"3\.0.*5\.0"),
          ("stone_over_5.0in", r"5\.0"), ("soft_soil_with_rock", r"soft soil with|चट्टान सहित|चटटान सहित"), ("soft_soil", r"soft soil|नर्म"),
          ("stacking_rejected_stones", r"stacking|अस्वीकृत"), ("rock", r"rock|चट्टान|चटटान")]


def _label(work: str, label: str) -> tuple[str, str] | None:
    """(category, area) from a row label; the area is None when columns carry it."""
    if work == "stone_mines":
        t = " ".join(label.lower().split())
        return next(((k, "any") for k, p in _STONE if re.search(p, t)), None)
    if work in ("agriculture", "mines", "construction"):
        c = o.category(label)
        return (c, "") if c else None
    a = o.area(label)
    return ("any", a) if a else None


def _areas(work: str, n: int) -> list[str]:
    return ["above", "below"][:n] if work == "mines" else ["A", "B", "C"][:n]


# Every central order prints its employments in this order, in English and again in Hindi. The Hindi captions
# often leave the employment out, so an unnamed table is placed by its shape and by what came before it.
SCHEDULE = [("agriculture", "ABC"), ("mines", "depth"), ("construction", "ABC"), ("loading", "area"), ("sweeping", "area"),
            ("watch_unarmed", "area"), ("watch_armed", "area")]


def _shape(table: list[list[str]], data: list[o.Row]) -> str | None:
    """How a table is laid out: categories by city class, categories by depth, or one row per city class."""
    if sum(o.area(r.label) in ("A", "B", "C") for r in data) >= 2:
        return "area"
    if sum(o.category(r.label) is not None for r in data) >= 2:
        heads = {o.area(c) for r in table[:3] for c in r[1:]}
        return "depth" if heads & {"above", "below"} else "ABC" if heads & {"A", "B", "C"} else None
    return None


def _place(shape: str | None, last: str | None) -> str | None:
    """The next employment in the schedule with this shape, only if nothing in between was skipped."""
    names = [w for w, _ in SCHEDULE]
    if shape is None or (last and last not in names):
        return None
    if last and dict(SCHEDULE)[last] == shape and shape != "area":
        return last
    i = names.index(last) + 1 if last else 0
    return names[i] if i < len(names) and SCHEDULE[i][1] == shape else None


def _crop_rows(base: str, t: int, nrows: int, again: bool, dtype: str) -> list[tuple[int, o.Row]]:
    out = []
    for r in range(nrows):
        try:
            text = patram.read(None, "ORDER_ROW", f"{base}/t{t}/r{r}" + ("/again" if again else ""), dtype)
        except patram.ReaderUnavailable:
            continue
        cells = [c.strip() for c in " ".join(text.split("\n")).strip().strip("|").split("|")]
        row = o.parse_row(cells, [])
        if row and (row.sums or row.singles):
            out.append((r, row))
    return out


def central_cells(order: str, pages, geometry: dict, suffix: str = "", dtype: str = "bf16", rows: bool = True):
    """Cells of one language run of a central order, plus a report that lists every table not read."""
    printed: list[Printed] = []
    allowance: dict[Key, list[str]] = {}
    reports, last_work = [], None
    for p in pages:
        base = f"{order}/p{p}{suffix}"
        rep = PageReport(p)
        reports.append(rep)
        try:
            tables = o.parse_tables(patram.read(None, "ORDER_TABLE", base, dtype))
        except patram.ReaderUnavailable:
            rep.unread.append("page not read")
            continue
        try:
            caps = o.captions(patram.read(None, "ORDER_CAPTIONS", f"{order}/p{p}"))
        except patram.ReaderUnavailable:
            caps = []
        ruled = geometry.get(base, [])
        rep.tables = len(tables)
        page_work = None                                        # employment named or placed earlier on this page
        for k, table in enumerate(tables):
            data = o.data_rows(table)
            if not data:
                continue
            work = o.work(caps[k]) if k < len(caps) else None
            if not work:                                        # the caption names no employment
                named = page_work and (page_work in ("stone_mines",) or dict(SCHEDULE).get(page_work) == _shape(table, data))
                work = page_work if named else _place(_shape(table, data), last_work)
            if not work:
                rep.unread.append(f"table {k + 1}: employment not identified")
                continue
            last_work = page_work = work
            crops, again = [], []
            if rows and len(ruled) == len(tables):
                n = len(ruled[k]["rows"])
                crops, again = _crop_rows(base, k, n, False, dtype), dict(_crop_rows(base, k, n, True, dtype))
            by_label = {_label(work, row.label): (r, row) for r, row in crops}
            is_rates = any(r.sums for r in data)
            for i, row in enumerate(data):
                lab = _label(work, row.label)
                if not lab:
                    rep.unread.append(f"table {k + 1}, row {i + 1}: label {row.label[:40]!r} not recognised")
                    continue
                rep.rows += 1
                r, crop = by_label.get(lab, (-1, None))
                vals = list((row.sums if is_rates else row.singles).values())
                cvals = list((crop.sums if is_rates else crop.singles).values()) if crop else []
                avals = list((again[r].sums if is_rates else again[r].singles).values()) if r in again else []
                areas = [lab[1]] if lab[1] else _areas(work, len(vals))
                if len(vals) != len(areas):
                    vals = vals[:len(areas)]
                for c, (a, v) in enumerate(zip(areas, vals)):
                    key = (work, lab[0], a)
                    cv = cvals[c] if len(cvals) == len(vals) else None
                    av = avals[c] if len(avals) == len(vals) else None
                    if is_rates:
                        cell = d.Cell("/".join(key), [v] + ([cv] if cv else []), source=f"{base}/t{k}/{i}/{c}", reread=av)
                        printed.append(Printed(key, p, k if r >= 0 else -1, r, c, len(vals), cell))
                    else:
                        allowance.setdefault(key, []).extend(x for x in (v, cv) if x)
    for x in printed:
        x.cell.allowance_table = allowance.get(x.key, [])
    return printed, reports


def maharashtra_cells(order: str, pages, geometry: dict, suffix: str = "", dtype: str = "bf16", rows: bool = True):
    """Monthly rows of basic | allowance | total repeated per zone. Digits are converted in code."""
    printed, reports = [], []

    def triples(cells: list[str]) -> list[tuple] | None:
        at = max((i for i, c in enumerate(cells) if o.category(c)), default=None)
        if at is None:
            return None
        nums = [whole(c) for c in cells[at + 1:] if c.strip(" -–|")]
        while nums and nums[-1] is None:
            nums.pop()
        return [tuple(nums[i:i + 3]) for i in range(0, len(nums) - 2, 3)] if len(nums) >= 3 else None

    for p in pages:
        base = f"{order}/p{p}{suffix}"
        rep = PageReport(p)
        reports.append(rep)
        try:
            tables = o.parse_tables(patram.read(None, "ORDER_TABLE", base, dtype))
        except patram.ReaderUnavailable:
            rep.unread.append("page not read")
            continue
        rep.tables = len(tables)
        found = [(cells, t) for table in tables for cells in table if (t := triples(cells))]
        ruled = geometry.get(base, [])
        reads: list[dict[int, list]] = [{}, {}]
        for t, tab in enumerate(ruled if rows else []):
            for n, again in enumerate(("", "/again")):
                k = 0
                for r in range(len(tab["rows"])):
                    try:
                        text = patram.read(None, "ORDER_ROW", f"{base}/t{t}/r{r}{again}", dtype)
                    except patram.ReaderUnavailable:
                        continue
                    if tr := triples([c.strip() for c in text.replace("\n", "|").strip("|").split("|")]):
                        reads[n][len(reads[n])] = (t, r, tr)
        # This order has no separate allowance table, so a sum that holds is weak evidence. A row counts only when
        # a row crop shows the same numbers, and only below the last break in the printed serial numbers.
        serials = [whole(cells[0]) if cells else None for cells, _ in found]
        safe = max((i for i in range(1, len(found)) if not serials[i] or not serials[i - 1] or int(serials[i]) - int(serials[i - 1]) not in (0, 1)), default=0)
        serial, idx = None, 0
        for i, (cells, tr) in enumerate(found):
            m = whole(cells[0]) if cells else None
            if m and m != serial:
                serial, idx = m, 0
            idx += 1
            rep.rows += 1
            aligned = [x.get(i) if len(x) == len(found) else None for x in reads]
            for z, v in enumerate(tr):
                more = [a[2][z] if a and z < len(a[2]) else None for a in aligned]
                key = (serial or f"p{p}?", str(idx), str(z + 1))
                if i < safe or v not in more:
                    v, more = (None, None, None), [None, None]
                    rep.unread.append(f"row {i + 1}, zone {z + 1}: not confirmed by a second read")
                t, r = aligned[0][:2] if aligned[0] else (-1, -1)
                printed.append(Printed(key, p, t, r, z, len(tr), d.Cell(
                    "/".join(key), [v] + ([more[0]] if more[0] else []), group=f"{p}/{serial}", source=f"{base}/{i}/{z}", reread=more[1])))
    return printed, reports


def manifest() -> list[dict]:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def geometry() -> dict:
    return json.loads((ROOT / "data/orders/geometry.json").read_text(encoding="utf-8"))


def costs() -> dict:
    """Digit confusion costs learned on development orders (written by evaluate.py --fit), else uniform."""
    f = ROOT / "data" / "confusion.json"
    return d.confusion_costs([tuple(x) for x in json.loads(f.read_text())]) if f.exists() else d.UNIFORM


SCHEMA = """
CREATE TABLE orders(id TEXT PRIMARY KEY, sphere TEXT NOT NULL, number TEXT, effective_from TEXT NOT NULL, effective_to TEXT,
  source_url TEXT NOT NULL, sha256 TEXT NOT NULL, divisor INT NOT NULL, title TEXT);
CREATE TABLE rates(id INTEGER PRIMARY KEY, order_id TEXT NOT NULL REFERENCES orders(id), work TEXT NOT NULL, category TEXT NOT NULL,
  area TEXT NOT NULL, unit TEXT NOT NULL CHECK(unit IN ('day','month','piece')), basic INT, allowance INT, total INT,
  status TEXT NOT NULL CHECK(status IN ('PROVEN','REPAIRED','UNREADABLE')), page INT NOT NULL, crop_path TEXT, box TEXT,
  evidence TEXT, raw_reads TEXT, reason TEXT, CHECK(status='UNREADABLE' OR basic + allowance = total));
CREATE INDEX rates_lookup ON rates(order_id, work, category, area);
CREATE TABLE areas(id INTEGER PRIMARY KEY, order_id TEXT NOT NULL REFERENCES orders(id), city TEXT NOT NULL, area TEXT NOT NULL);
"""


def publish(db: pathlib.Path = DB) -> dict:
    """Decode every recorded central order into a fresh database. English and Hindi printings are decoded
    together, so each can support the other; if they still end up different, neither rate is used."""
    db.unlink(missing_ok=True)
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    geo, cost, stats = geometry(), costs(), {}
    for m in manifest():
        if not m["verdicts"]:
            continue
        printed = [x for pages in m["runs"] for x in central_cells(m["id"], range(pages[0], pages[1] + 1), geo)[0]]
        if not printed:
            continue
        con.execute("INSERT INTO orders VALUES(?,?,?,?,?,?,?,?,?)", [m[k] for k in (
            "id", "sphere", "number", "effective_from", "effective_to", "source_url", "sha256", "divisor", "title")])
        con.executemany("INSERT INTO areas(order_id,city,area) VALUES(?,?,?)", [(m["id"], c, a) for a, cs in m["areas"].items() for c in cs])
        best: dict[Key, list] = {}
        for x, dec in zip(printed, d.decode([x.cell for x in printed], cost)):
            best.setdefault(x.key, []).append((x, dec))
        for key, xs in best.items():
            values = {dec.value for _, dec in xs if dec.value}
            x, dec = min(xs, key=lambda y: (y[1].status == d.UNREADABLE, y[0].table < 0, y[1].status == d.REPAIRED, y[0].page))
            status = dec.status if len(values) <= 1 else d.UNREADABLE
            b, a, t = dec.value if status != d.UNREADABLE else (None, None, None)
            stats[m["id"], status] = stats.get((m["id"], status), 0) + 1
            crop = f"{m['id']}/p{x.page}/t{x.table}/r{x.row}" if x.table >= 0 else None
            con.execute("INSERT INTO rates(order_id,work,category,area,unit,basic,allowance,total,status,page,crop_path,box,evidence,raw_reads,reason)"
                        " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (m["id"], *key, "piece" if key[0] == "stone_mines" else "day", b, a, t, status, x.page, crop,
                         json.dumps([x.col, x.cols]), json.dumps(dec.evidence), json.dumps(x.cell.reads),
                         dec.reason if len(values) <= 1 else "two printings of the order disagree"))
    con.commit()
    con.close()
    return stats


def write_crops(db: pathlib.Path = DB, out: pathlib.Path = ROOT / "data" / "crops") -> int:
    """One image per ruled table that holds a published rate, so the app never needs the PDFs."""
    import cv2
    out.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db)
    want = {tuple(re.fullmatch(r"(.+)/p(\d+)/t(\d+)/r\d+", c).groups()) for (c,) in con.execute("SELECT DISTINCT crop_path FROM rates WHERE crop_path IS NOT NULL")}
    con.close()
    geo, n = geometry(), 0
    for order, page, t in sorted(want):
        f = out / f"{order}_p{page}_t{t}.png"
        if not f.exists():
            img = o.flatten(o.render(str(ROOT / f"data/orders/pdf/{order}.pdf"), int(page)))
            x0, y0, x1, y1 = geo[f"{order}/p{page}"][int(t)]["box"]
            c = cv2.cvtColor(img[max(0, y0 - 8):y1 + 8, max(0, x0 - 8):x1 + 8], cv2.COLOR_RGB2GRAY)
            cv2.imwrite(str(f), c, [cv2.IMWRITE_PNG_COMPRESSION, 9])
            n += 1
    return n


def highlight(crop_path: str, box: str, geo: dict) -> dict:
    """Where the printed sum sits inside its table image, in percent."""
    order, page, t, r = re.fullmatch(r"(.+)/p(\d+)/t(\d+)/r(\d+)", crop_path).groups()
    g = geo[f"{order}/p{page}"][int(t)]
    col, n = json.loads(box)
    x0, y0, x1, y1 = g["box"]
    w, h = x1 - x0 + 16, y1 - y0 + 16
    a, b = g["rows"][int(r)]
    cols = g["cols"]
    left, right = (cols[1 + col], cols[2 + col]) if n > 1 and len(cols) == n + 2 else (cols[1] if len(cols) > 2 else x0, x1)
    pc = lambda v, whole_: round(100 * v / whole_, 2)
    return dict(left=pc(left - x0 + 8, w), top=pc(a - y0 + 8, h), width=pc(right - left, w), height=pc(b - a, h), ratio=round(w / h, 4))


def read_page(img, id: str | None = None) -> list[dict]:
    """An order page nobody has seen before: every printed sum with its status. Row crops are read only
    where the page read does not already add up, which keeps a clean page to one model call."""
    img = o.flatten(img)
    tables = [o.data_rows(t) for t in o.parse_tables(patram.read(img, "ORDER_TABLE", id))]
    ruled = o.find_tables(img)
    singles: dict = {}
    for data in tables:
        for row in data:
            for c, v in row.singles.items():
                singles.setdefault((" ".join(row.label.lower().split()), c), []).append(v)
    cells, meta = [], []
    for k, data in enumerate(tables):
        broken = [i for i, row in enumerate(data) if any(int(v[0]) + int(v[1]) != int(v[2]) for v in row.sums.values() if all(v))]
        crops, again = {}, {}
        if broken and len(ruled) == len(tables):
            first = len(ruled[k].rows) - len(data)
            for i in broken if first >= 0 else []:
                for dst, args, tail in ((crops, {}, ""), (again, dict(pad=14, scale=1.5), "/again")):
                    try:
                        text = patram.read(o.crop_row(img, ruled[k], first + i, **args), "ORDER_ROW", f"{id}/t{k}/r{first + i}{tail}" if id else None)
                    except patram.ReaderUnavailable:
                        continue
                    r = o.parse_row([c.strip() for c in text.replace("\n", " ").strip("| ").split("|")], [])
                    if r and len(r.sums) == len(data[i].sums):
                        dst[i] = list(r.sums.values())
        for i, row in enumerate(data):
            for c, (col, v) in enumerate(row.sums.items()):
                cells.append(d.Cell(f"{k}/{i}/{c}", [v] + ([crops[i][c]] if i in crops else []), source=f"{k}/{i}/{c}",
                                    allowance_table=singles.get((" ".join(row.label.lower().split()), col), []),
                                    reread=again[i][c] if i in again else None))
                meta.append(dict(table=k + 1, label=row.label[:80], column="" if col.startswith("#") else col))
    return [dict(m, read=c.reads[0], status=x.status, value=x.value, evidence=x.evidence, reason=x.reason)
            for m, c, x in zip(meta, cells, d.decode(cells, costs()))]
