"""Order reader: PDF -> page images -> row crops, and Patram's text -> candidate cells.

Crops come from the ruling lines on the paper (Patram's own boxes are not usable). Reads are kept
separate here; only the decoder combines them."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser

import cv2
import numpy as np

from .digits import SUM_RE, ascii_digits, whole

DPI = 200


# ---------- pixels ----------

def render(pdf, page: int, dpi: int = DPI) -> np.ndarray:
    """1-based page of a PDF (path or bytes) as an RGB array."""
    import pymupdf
    doc = pymupdf.open(stream=pdf, filetype="pdf") if isinstance(pdf, bytes) else pymupdf.open(pdf)
    with doc:
        p = doc[page - 1].get_pixmap(dpi=dpi, colorspace=pymupdf.csRGB)
        return np.frombuffer(p.samples, np.uint8).reshape(p.height, p.width, 3).copy()


def _lines(img: np.ndarray):
    grey = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    ink = cv2.adaptiveThreshold(grey, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 25, 12)
    w = img.shape[1]
    h = cv2.morphologyEx(cv2.dilate(ink, np.ones((3, 1), np.uint8)), cv2.MORPH_OPEN, np.ones((1, w // 28), np.uint8))
    v = cv2.morphologyEx(cv2.dilate(ink, np.ones((1, 3), np.uint8)), cv2.MORPH_OPEN, np.ones((w // 60, 1), np.uint8))
    return h, v


def deskew(img: np.ndarray) -> np.ndarray:
    """Rotate so ruling lines are level. Pages without long lines are returned unchanged."""
    small = cv2.resize(img, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    h, _ = _lines(small)
    seg = cv2.HoughLinesP(h, 1, np.pi / 1800, 100, minLineLength=small.shape[1] // 5, maxLineGap=10)
    if seg is None:
        return img
    seg = seg.reshape(-1, 4)
    ang = [np.degrees(np.arctan2(y2 - y1, x2 - x1)) for x1, y1, x2, y2 in seg]
    ang = [a for a in ang if abs(a) < 8]
    a = float(np.median(ang)) if ang else 0.0
    if abs(a) < 0.1:
        return img
    H, W = img.shape[:2]
    return cv2.warpAffine(img, cv2.getRotationMatrix2D((W / 2, H / 2), a, 1), (W, H),
                          flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255))


def flatten(img: np.ndarray) -> np.ndarray:
    """Deskew, then square up a page-wide table photographed at an angle (phone scans)."""
    img = deskew(img)
    h, v = _lines(img)
    H, W = img.shape[:2]
    n, lab, stats, _ = cv2.connectedComponentsWithStats(cv2.dilate(h | v, np.ones((7, 7), np.uint8)))
    if n < 2:
        return img
    k = 1 + int(np.argmax(stats[1:, 2] * stats[1:, 3]))
    x, y, w, hh, _ = stats[k]
    if w < W * 0.6 or hh < H * 0.3:
        return img
    ys, xs = np.nonzero(lab == k)
    s, d = xs + ys, xs - ys
    quad = np.float32([[xs[i], ys[i]] for i in (s.argmin(), d.argmax(), s.argmax(), d.argmin())])
    if np.ptp(quad[[0, 3], 0]) + np.ptp(quad[[1, 2], 0]) + np.ptp(quad[[0, 1], 1]) + np.ptp(quad[[2, 3], 1]) < 12:
        return img
    box = np.float32([[x, y], [x + w, y], [x + w, y + hh], [x, y + hh]])
    return cv2.warpPerspective(img, cv2.getPerspectiveTransform(quad, box), (W, H), flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255))


def _runs(on: np.ndarray, gap: int) -> list[int]:
    idx = np.flatnonzero(on)
    if not len(idx):
        return []
    return [int(g.mean()) for g in np.split(idx, np.flatnonzero(np.diff(idx) > gap) + 1)]


@dataclass
class Table:
    box: tuple[int, int, int, int]                    # x0, y0, x1, y1
    rows: list[tuple[int, int]]                       # y0, y1 between ruling lines
    cols: list[int]                                   # x of vertical rules


def find_tables(img: np.ndarray) -> list[Table]:
    """Ruled tables from top to bottom, on an already deskewed page."""
    h, v = _lines(img)
    H, W = img.shape[:2]
    grid = cv2.dilate(h | v, np.ones((5, 5), np.uint8))
    n, _, stats, _ = cv2.connectedComponentsWithStats(grid)
    out = []
    for x, y, w, hh, _ in stats[1:n]:
        if w < W * 0.3 or hh < H * 0.03:
            continue
        ys = _runs(h[y:y + hh, x:x + w].mean(axis=1) / 255 > 0.45, 6)
        ys = [int(y) + k for k in ys]
        rows = [(a, b) for a, b in zip(ys, ys[1:]) if b - a >= H * 0.008]
        if len(rows) < 2:
            continue
        xs = [int(x) + k for k in _runs(v[y:y + hh, x:x + w].mean(axis=0) / 255 > 0.35, 8)]
        out.append(Table((int(x), int(y), int(x + w), int(y + hh)), rows, xs))
    return sorted(out, key=lambda t: t.box[1])


def crop_row(img: np.ndarray, t: Table, r: int, pad: int = 6, scale: float = 1.0) -> np.ndarray:
    y0, y1 = t.rows[r]
    x0, x1 = t.box[0], t.box[2]
    c = img[max(0, y0 - pad):y1 + pad, max(0, x0 - pad):x1 + pad]
    return c if scale == 1 else cv2.resize(c, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)


# ---------- model text ----------

class _Grid(HTMLParser):
    """HTML tables as rectangular grids, with rowspan and colspan filled in."""

    def __init__(self):
        super().__init__()
        self.tables, self._rows, self._cell, self._span = [], None, None, {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "table":
            self._rows, self._span = [], {}
        elif tag == "tr" and self._rows is not None:
            self._end_cell()
            self._rows.append([])
        elif tag in ("td", "th") and self._rows is not None:
            self._end_cell()
            if not self._rows:
                self._rows.append([])
            n = lambda k: min(60, int(a[k])) if (a.get(k) or "").isdigit() and int(a[k]) else 1
            self._cell = ["", n("rowspan"), n("colspan")]
        elif tag == "br" and self._cell:
            self._cell[0] += " "

    def handle_data(self, data):
        if self._cell:
            self._cell[0] += data

    def _fill(self):
        r = len(self._rows) - 1
        while (r, len(self._rows[r])) in self._span:
            self._rows[r].append(self._span.pop((r, len(self._rows[r]))))

    def _end_cell(self):
        if not self._cell:
            return
        text, rs, cs = self._cell
        self._cell = None
        self._fill()
        r, text = len(self._rows) - 1, " ".join(text.split())
        for _ in range(cs):
            c = len(self._rows[r])
            self._rows[r].append(text)
            for k in range(1, rs):
                self._span[r + k, c] = text

    def handle_endtag(self, tag):
        if tag in ("td", "th", "tr", "table") and self._rows is not None:
            self._end_cell()
            if tag == "tr" and self._rows:
                self._fill()
            if tag == "table":
                self.tables.append([r for r in self._rows if r])
                self._rows = None

    def close(self):
        super().close()
        if self._rows:                       # output cut off before </table>
            self._end_cell()
            self.tables.append([r for r in self._rows if r])
            self._rows = None


def parse_tables(text: str) -> list[list[list[str]]]:
    g = _Grid()
    g.feed(text or "")
    g.close()
    return g.tables


def category(s: str) -> str | None:
    t = re.sub(r"[\s\-–]+", "", s.lower())
    if re.search(r"semi|अर्ध|अर्थकुशल", t):
        return "semi_skilled"
    if re.search(r"highly|अति|अत्यधिक", t):
        return "highly_skilled"
    if re.search(r"unskilled|अकुशल", t):
        return "unskilled"
    if re.search(r"skilled|कुशल", t):
        return "skilled"
    return None


_AREAS = {"a": "A", "b": "B", "c": "C", "क": "A", "ख": "B", "ग": "C", "ए": "A", "बी": "B", "सी": "C"}


def area(s: str) -> str | None:
    t = s.lower()
    if re.search(r"above|ऊपर|उपर", t):
        return "above"
    if re.search(r"below|नीचे", t):
        return "below"
    t = re.sub(r"area|क्षेत्र|[\s'\"“”‘’`´\-–().:]+", "", t)
    return _AREAS.get(t)


def work(s: str) -> str | None:
    t = s.lower()
    if re.search(r"watch|वॉच|वाच|निगरानी", t):
        return "watch_unarmed" if re.search(r"without|बिना", t) else "watch_armed" if re.search(r"with|साथ", t) else None
    for key, pat in (("sweeping", r"sweep|सफाई"), ("loading", r"loading|लोडिंग|goods.?shed|गुड्स"),
                     ("construction", r"construction|सड़क|निर्माण"), ("agriculture", r"agricultur|कृषि")):
        if re.search(pat, t):
            return key
    if re.search(r"gypsum|barytes|जिप्सम|बैराइट", t):
        return "mines"
    if re.search(r"stone mines|पत्थर खान", t):
        return "stone_mines"
    return None


def captions(text: str) -> list[str]:
    """ORDER_CAPTIONS output: a JSON list, or one caption per line if the JSON is broken."""
    m = re.search(r"\[.*\]", text or "", re.S)
    if m:
        try:
            v = json.loads(m.group())
            return [str(x.get("caption", "") if isinstance(x, dict) else x) for x in v]
        except ValueError:
            pass
    return [ln.strip(" -*") for ln in (text or "").splitlines() if ln.strip()]


@dataclass
class Row:
    """One table row with numbers in it: a label and either sums or single amounts by column."""
    label: str
    sums: dict[str, tuple] = field(default_factory=dict)       # column key -> (basic, allowance, total)
    singles: dict[str, str] = field(default_factory=dict)      # column key -> amount


def _sum(text: str):
    m = SUM_RE.search(ascii_digits(text))
    return tuple(whole(g) for g in m.groups()) if m else None


def parse_row(cells: list[str], heads: list[str]) -> Row | None:
    """A row of cell texts. Column keys come from the headers, or from position when they are missing."""
    if not cells:
        return None
    row = Row(cells[0])
    per_cell = [(i, s) for i, c in enumerate(cells) if (s := _sum(c))]
    if per_cell:
        for n, (i, s) in enumerate(per_cell):
            row.sums[(area(heads[i]) if i < len(heads) else None) or f"#{n}"] = s
        return row
    joined = _sum(" ".join(cells[1:]))
    if joined:
        row.sums["#0"] = joined
        return row
    gap = re.fullmatch(r"\W*(\d[\d,]*)\s*\+\s*(?:\+\s*)?=\s*(\d[\d,]*)\W*", ascii_digits(" ".join(cells[1:])))
    if gap:                                  # "637 | + | = 981": the allowance was left out, and stays unread
        row.sums["#0"] = (whole(gap[1]), None, whole(gap[2]))
        return row
    nums = [(i, whole(c)) for i, c in enumerate(cells) if i and whole(c)]
    if nums and not any(re.search(r"[+=]", c) for c in cells):
        for n, (i, v) in enumerate(nums):
            row.singles[(area(heads[i]) if i < len(heads) else None) or f"#{n}"] = v
        return row
    return None


def data_rows(table: list[list[str]]) -> list[Row]:
    heads: list[str] = []
    out = []
    for cells in table:
        found = [area(c) for c in cells[1:]]
        if any(found) and not any(_sum(c) or whole(c) for c in cells):
            heads = cells
            continue
        r = parse_row(cells, heads)
        if r and (r.sums or r.singles):
            out.append(r)
    # In a table of sums, a row with loose numbers is a damaged row, never an allowance.
    return [r for r in out if r.sums] if any(r.sums for r in out) else out
