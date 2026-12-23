"""Download the wage orders named in data/orders/manifest.json and check them against their recorded SHA-256."""
import hashlib, json, pathlib, sys, urllib.request

D = pathlib.Path(__file__).parents[1] / "data/orders"
bad = 0
for m in json.loads((D / "manifest.json").read_text(encoding="utf-8")):
    f, url = D / "pdf" / f"{m['id']}.pdf", m.get("file_url") or m["source_url"]
    f.parent.mkdir(exist_ok=True)
    try:
        data = f.read_bytes() if f.exists() else urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
    except OSError as e:
        print("FAILED", m["id"], e); bad += 1; continue
    if hashlib.sha256(data).hexdigest() != m["sha256"]:
        print("DIFFERENT FILE", m["id"], url); bad += 1; continue
    f.write_bytes(data)
    print("ok", m["id"])
sys.exit(bad)
