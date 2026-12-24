"""Break-a-digit test: every possible one-digit mistake in every hand-labelled rate of one order, through the real decoder.
It measures the checker only. The mistakes are made on purpose; this is NOT Patram's accuracy.
usage: python tools/break_test.py [order]"""
import json, pathlib, sys
from collections import Counter
ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from baaki import decoder


def run(order: str) -> dict:
    rows = [json.loads(x) for x in open(ROOT / "data/labels/central.jsonl", encoding="utf-8")]
    rows = [r for r in rows if r["order"] == order]
    true = [tuple(str(r[k]) for k in ("basic", "allowance", "total")) for r in rows]
    n = {k: Counter() for k in ("sum_only", "whole_order", "whole_order_no_second_look")}
    for i, t in enumerate(true):
        rest = [decoder.Cell(str(j), [x], source=str(j)) for j, x in enumerate(true) if j != i]
        for a in range(3):
            for b, was in enumerate(t[a]):
                for d in "0123456789":
                    if d == was or (b == 0 and d == "0"):
                        continue
                    bad = list(t); bad[a] = t[a][:b] + d + t[a][b + 1:]
                    cell = lambda again: decoder.Cell("x", [tuple(bad)], source="x", reread=again)
                    for name, cells, kw in (("sum_only", [cell(t)], {}), ("whole_order", [cell(t), *rest], {}), ("whole_order_no_second_look", [cell(None), *rest], dict(require_reread=False))):
                        r = decoder.decode(cells, **kw)[0]
                        n[name]["wrong" if r.value and tuple(map(str, r.value)) != t else "repaired" if r.value else "refused"] += 1
    return dict(order=order, rates=len(rows), printed_once=sum(v == 1 for v in Counter(true).values()), mistakes=sum(n["sum_only"].values()), **{k: dict(v) for k, v in n.items()})


if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1] if len(sys.argv) > 1 else "central-2026-10"), indent=1))
