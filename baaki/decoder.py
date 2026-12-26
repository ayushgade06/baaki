"""Constraint decoder: prove, repair or refuse every printed rate.

A wage order prints its own evidence: basic + allowance = total, the allowance again in its own
table, and the same rate again elsewhere. A broken sum says only that *something* is wrong, so a
digit changes only when a second, independent fact on the paper leaves one answer AND a fresh read
of the row crop shows that answer. Standard library only, deterministic.
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field

PROVEN, REPAIRED, UNREADABLE = "PROVEN", "REPAIRED", "UNREADABLE"
Triple = tuple[int, int, int]


@dataclass
class Cell:
    """One printed rate and everything read about it. Reads are digit strings, never merged."""
    key: str
    reads: list[tuple[str | None, str | None, str | None]]   # (basic, allowance, total) per read
    allowance_table: list[str] = field(default_factory=list)  # C2: reads of the separate table
    group: str | None = None                                  # C3: industry group, if any
    source: str = ""                                          # where printed; C4 needs another place
    reread: tuple[str | None, str | None, str | None] | None = None  # fresh read of the row crop


@dataclass
class Decision:
    key: str
    status: str
    value: Triple | None = None
    before: tuple | None = None
    evidence: list[str] = field(default_factory=list)
    margin: float | None = None
    options: list[Triple] = field(default_factory=list)       # every fix the sum alone would allow
    reason: str = ""


def confusion_costs(pairs: list[tuple[str, str]]) -> dict[tuple[str, str], float]:
    """-log P(read | printed) with add-one smoothing. `pairs` must come from development orders."""
    seen: Counter = Counter()
    for printed, read in pairs:
        if len(printed) == len(read):
            seen.update(zip(printed, read))
    digits = "0123456789"
    return {(p, r): -math.log((seen[p, r] + 1) / (sum(seen[p, x] for x in digits) + 10))
            for p in digits for r in digits if p != r}


UNIFORM = confusion_costs([])


def candidates(reads: list[str], costs=UNIFORM) -> dict[int, float]:
    """Each read at cost 0, plus every string one digit substitution away at its confusion cost."""
    out: dict[int, float] = {}
    for s in {r for r in reads if r and r.isascii() and r.isdigit()}:
        out[int(s)] = 0.0
    for s in {r for r in reads if r and r.isascii() and r.isdigit()}:
        for i, r in enumerate(s):
            for p in "0123456789":
                if p == r or (i == 0 and p == "0" and len(s) > 1):
                    continue
                v = int(s[:i] + p + s[i + 1:])
                out[v] = min(out.get(v, math.inf), costs[p, r])
    return out


def _as_int(t) -> Triple | None:
    return tuple(int(x) for x in t) if t and all(x and x.isdigit() for x in t) else None


def _holds(t: Triple | None) -> bool:
    return bool(t) and t[0] + t[1] == t[2]


def group_allowances(cells: list[Cell], share: float = 0.7) -> dict[str, int]:
    """C3: an industry's allowance, learned only when at least `share` of its rows agree."""
    votes: dict[str, Counter] = {}
    for c in cells:
        if c.group:
            first = next((r[1] for r in c.reads if r[1] and r[1].isdigit()), None)
            if first:
                votes.setdefault(c.group, Counter())[int(first)] += 1
    out = {}
    for g, n in votes.items():
        v, k = n.most_common(1)[0]
        if sum(n.values()) >= 3 and k / sum(n.values()) >= share:
            out[g] = v
    return out


def decode(cells: list[Cell], costs=UNIFORM, tau: float = 0.5,
           use=frozenset({"C2", "C3", "C4"}), require_reread: bool = True) -> list[Decision]:
    group = group_allowances(cells) if "C3" in use else {}
    # C4: rates whose own sum holds as read, by place printed
    printed: dict[Triple, set[str]] = {}
    if "C4" in use:
        for c in cells:
            for r in c.reads:
                t = _as_int(r)
                if _holds(t):
                    printed.setdefault(t, set()).add(c.source or c.key)
    return [_decide(c, costs, tau, use, group.get(c.group), printed, require_reread) for c in cells]


def _decide(c: Cell, costs, tau, use, group_allowance, printed, require_reread) -> Decision:
    before = next((r for r in c.reads if any(r)), None)
    d = Decision(c.key, UNREADABLE, before=before)
    seen = [{r[i] for r in c.reads if r[i] and r[i].isascii() and r[i].isdigit()} for i in range(3)]
    table = {int(a) for a in c.allowance_table if a and a.isdigit()} if "C2" in use else set()
    if seen[0] and seen[2] and not seen[1]:      # allowance left out of the sum: its own table may supply it
        seen[1] = {str(a) for a in table}
    if not all(seen):
        d.reason = "a number could not be read"
        return d

    def support(t: Triple) -> list[str]:
        out = []
        if table and t[1] in table:
            out.append("C2")
        if group_allowance is not None and t[1] == group_allowance:
            out.append("C3")
        if printed.get(t, set()) - {c.source or c.key}:
            out.append("C4")
        return out

    totals = {int(x) for x in seen[2]}
    as_read = sorted({(int(b), int(a), int(b) + int(a)) for b in seen[0] for a in seen[1]
                      if int(b) + int(a) in totals})
    if as_read:
        # A sum can hold by accident (two misreads), so the allowance table may still veto it.
        ok = [t for t in as_read if not table or t[1] in table]
        if len(ok) > 1:
            ok = [t for t in ok if support(t)]
        if len(ok) == 1:
            d.status, d.value, d.evidence = PROVEN, ok[0], ["C1", *support(ok[0])]
        else:
            d.reason = ("the allowance table disagrees" if not ok and table
                        else "two readings add up and nothing on the page settles it")
        return d

    basics, allowances, totals = (candidates(sorted(x), costs) for x in seen)
    solutions = sorted((cb + ca + totals[b + a], (b, a, b + a))
                       for b, cb in basics.items() for a, ca in allowances.items() if b + a in totals)
    d.options = [t for _, t in solutions]
    # Independent evidence must pick the answer; the sum alone never does.
    backed = [(cost, t) for cost, t in solutions if support(t) and (not table or t[1] in table)]
    if not backed:
        d.reason = "the sum is broken and nothing else on the page says where"
        return d
    # When several fixes are about equally likely, the same rate printed elsewhere may settle it.
    # It never promotes a less likely fix over a clearly simpler one.
    near = [x for x in backed if x[0] - backed[0][0] <= tau]
    if len(near) > 1:
        near = [x for x in near if "C4" in support(x[1])] or near
    backed = near + [x for x in backed if x[0] - backed[0][0] > tau]
    d.margin = math.inf if len(backed) == 1 else backed[1][0] - backed[0][0]
    best = backed[0][1]
    d.evidence = ["C1", *support(best)]
    if d.margin <= tau:
        d.reason = "more than one correction fits the evidence"
    elif require_reread and _as_int(c.reread) != best:
        d.reason = "a fresh look at the row did not confirm the correction"
    else:
        d.status, d.value = REPAIRED, best
    return d
