"""Everything Patram must read, as images plus jobs.jsonl. Ids are stable, so recorded text replays anywhere.
usage: python tools/build_jobs.py OUT_DIR"""
import json, pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import cv2, numpy as np
ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from baaki import orders as o

PAGES = {"central-2025-10": range(1, 19), "central-2026-04": range(1, 16), "central-2026-10": range(1, 31),
         "delhi-2024-10": [1], "delhi-2025-04": [1], "maharashtra-2025-01": range(4, 9)}
STRESS_PAGES = [1, 3, 5, 9, 11, 12, 13, 16, 19, 20, 24, 26, 27, 28]      # ruled rate tables of the October 2026 test order


def stress(img, kind, seed):
    r = np.random.default_rng(seed)
    h, w = img.shape[:2]
    if kind == "blur":
        return cv2.GaussianBlur(img, (0, 0), 2.6)
    if kind == "lowres":
        return cv2.resize(cv2.resize(img, None, fx=.36, fy=.36, interpolation=cv2.INTER_AREA), (w, h), interpolation=cv2.INTER_LINEAR)
    if kind == "photocopy":     # third-generation copy: thickened, speckled, hard threshold
        g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_RGB2GRAY), (0, 0), 1.5).astype(np.float32) + r.normal(0, 38, (h, w))
        g = cv2.GaussianBlur(g, (0, 0), .8)
        return np.repeat(np.where(g > 168, 255, 25).astype(np.uint8)[:, :, None], 3, 2)
    M = cv2.getRotationMatrix2D((w / 2, h / 2), 3.0, 1)                    # skew plus mild blur
    return cv2.GaussianBlur(cv2.warpAffine(img, M, (w, h), borderValue=(255, 255, 255)), (0, 0), 1.4)


def page(a):
    cv2.setNumThreads(1)
    out, order, p, kind = a
    d, jobs = pathlib.Path(out) / "img", []

    def put(name, img, *prompts, **kw):
        f = name.replace("/", "_") + ".png"
        cv2.imwrite(str(d / f), cv2.cvtColor(img, cv2.COLOR_RGB2GRAY), [cv2.IMWRITE_PNG_COMPRESSION, 6])
        jobs.extend(dict(id=name, file=f, prompt=q, **kw) for q in prompts)

    base = f"{order}/p{p}" + (f"~{kind}" if kind else "")
    done = pathlib.Path(out) / "done" / (base.replace("/", "_") + ".json")
    if done.exists():                       # delete OUT_DIR/done after changing how pages are prepared
        return json.loads(done.read_text())
    raw = o.render(str(ROOT / f"data/orders/pdf/{order}.pdf"), p)
    if kind:
        raw = stress(raw, kind, p)
    img = o.flatten(raw)
    put(base, img, *(("ORDER_TABLE",) if kind else ("ORDER_TABLE", "ORDER_CAPTIONS", "ORDER_META")))
    if not kind:
        put(base + "/raw", raw, "PLAIN")
    boxes = []
    for t, tab in enumerate(o.find_tables(img)):
        boxes.append(dict(box=tab.box, rows=tab.rows, cols=tab.cols))
        for r in range(len(tab.rows)):
            put(f"{base}/t{t}/r{r}", o.crop_row(img, tab, r), "ORDER_ROW")
            put(f"{base}/t{t}/r{r}/again", o.crop_row(img, tab, r, pad=14, scale=1.5), "ORDER_ROW")
    done.write_text(json.dumps([base, jobs, boxes]))
    return base, jobs, boxes


if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1])
    for sub in ("img", "done"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    todo = [(str(out), k, p, None) for k, v in PAGES.items() for p in v]
    todo += [(str(out), "central-2026-10", p, s) for s in ("blur", "lowres", "photocopy", "skew") for p in STRESS_PAGES]
    jobs, geo = [], {}
    with ProcessPoolExecutor(8) as ex:
        for base, j, b in ex.map(page, todo, chunksize=4):
            jobs += j
            geo[base] = b
    for f in sorted((ROOT / "data/payslips/img").glob("*.jpg")):
        (out / "img" / f"slip_{f.name}").write_bytes(f.read_bytes())
        jobs += [dict(id=f"slip/{f.stem}", file=f"slip_{f.name}", prompt=q) for q in ("SLIP_JSON", "SLIP_MD", "PLAIN")]
    rank = {"ORDER_TABLE": 0, "SLIP_JSON": 1, "SLIP_MD": 1, "ORDER_CAPTIONS": 2, "ORDER_ROW": 3, "ORDER_META": 4, "PLAIN": 5}
    jobs.sort(key=lambda j: ("~" in j["id"], rank[j["prompt"]]))
    (out / "jobs.jsonl").write_text("".join(json.dumps(j) + "\n" for j in jobs), encoding="utf-8")
    (ROOT / "data/orders/geometry.json").write_text(json.dumps(geo), encoding="utf-8")
    from collections import Counter
    print(len(jobs), "jobs", Counter((j["prompt"], "~" in j["id"]) for j in jobs))
