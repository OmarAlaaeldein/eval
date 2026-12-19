"""Weighted, stratified sampling of questions by class.

You give a weight per class, a total size, a minimum per class and a seed. Each class
gets a quota (its weight share of the total, at least the minimum). Classes are filled
from the scarcest first. A question can carry several classes, but it is drawn once
and credited to the one class it was drawn for, so it never counts twice toward the
quotas or the weighted score. Within a class, questions are spread evenly across tasks
so one large dataset can't fill the class alone (turn off with balance_tasks=False).
Same index + same settings + same seed = the same sample.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def quotas(weights: dict[str, float], total: int, minimum: int) -> dict[str, int]:
    """Largest-remainder split of `total` by weight, with at least `minimum` per class."""
    w = {c: float(v) for c, v in weights.items() if float(v) > 0}
    if not w:
        raise ValueError("give at least one class a positive weight")
    if minimum * len(w) > total:
        raise ValueError(f"minimum {minimum} x {len(w)} classes is more than the total {total}")
    s = sum(w.values())
    spare = total - minimum * len(w)
    raw = {c: spare * v / s for c, v in w.items()}
    q = {c: minimum + math.floor(x) for c, x in raw.items()}
    left = total - sum(q.values())
    for c in sorted(raw, key=lambda c: (-(raw[c] - math.floor(raw[c])), c))[:left]:
        q[c] += 1
    return q


def _draw_balanced(rng: random.Random, pool: list[dict[str, Any]], k: int, balance_tasks: bool) -> list[dict[str, Any]]:
    if k >= len(pool):
        return list(pool)
    if not balance_tasks:
        return rng.sample(pool, k)
    by_task: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in pool:
        by_task[r["task_id"]].append(r)
    for rows in by_task.values():
        rng.shuffle(rows)
    order = sorted(by_task)
    rng.shuffle(order)
    out: list[dict[str, Any]] = []
    i = 0
    while len(out) < k:  # round-robin over tasks until the quota is met
        t = order[i % len(order)]
        if by_task[t]:
            out.append(by_task[t].pop())
        i += 1
        if all(not v for v in by_task.values()):
            break
    return out


def sample(index: list[dict[str, Any]], weights: dict[str, float], total: int, minimum: int = 0,
           seed: int = 1234, balance_tasks: bool = True, tasks: set[str] | None = None,
           refill: bool = True) -> dict[str, Any]:
    """Return a manifest: the drawn questions, each credited to one class, plus a summary."""
    rng = random.Random(seed)
    rows = [r for r in index if tasks is None or r["task_id"] in tasks]
    present = {c for r in rows for c in r["classes"]}
    absent = sorted(c for c, v in weights.items() if float(v) > 0 and c not in present)
    weights = {c: v for c, v in weights.items() if c in present}
    q = quotas(weights, total, minimum)
    pools: dict[str, list[dict[str, Any]]] = {c: [r for r in rows if c in r["classes"]] for c in q}
    taken: set[tuple[str, str]] = set()
    items: list[dict[str, Any]] = []
    shortfall: dict[str, int] = {}

    def key(r: dict[str, Any]) -> tuple[str, str]:
        return (r["task_id"], r["sample_id"])

    for c in sorted(q, key=lambda c: (len(pools[c]), c)):  # scarcest class first
        pool = [r for r in pools[c] if key(r) not in taken]
        got = _draw_balanced(rng, pool, q[c], balance_tasks)
        for r in got:
            taken.add(key(r))
            items.append({"task_id": r["task_id"], "sample_id": r["sample_id"], "subtask": r.get("subtask", ""),
                          "credited_class": c, "classes": r["classes"]})
        if len(got) < q[c]:
            shortfall[c] = q[c] - len(got)

    if refill and shortfall:
        # hand unfilled places to classes that still have questions, in proportion to their weights
        missing = sum(shortfall.values())
        open_classes = {c: weights[c] for c in q if c not in shortfall}
        if open_classes:
            extra = quotas(open_classes, missing, 0)
            for c in sorted(extra, key=lambda c: (len(pools[c]), c)):
                pool = [r for r in pools[c] if key(r) not in taken]
                for r in _draw_balanced(rng, pool, extra[c], balance_tasks):
                    taken.add(key(r))
                    items.append({"task_id": r["task_id"], "sample_id": r["sample_id"],
                                  "subtask": r.get("subtask", ""), "credited_class": c, "classes": r["classes"]})

    counts = Counter(i["credited_class"] for i in items)
    return {
        "created": dt.datetime.now().isoformat(timespec="seconds"),
        "settings": {"weights": weights, "total": total, "minimum": minimum, "seed": seed,
                     "balance_tasks": balance_tasks, "refill": refill,
                     "tasks": sorted(tasks) if tasks else None},
        "quotas": q,
        "counts": dict(sorted(counts.items())),
        "shortfall": shortfall,
        "absent_classes": absent,
        "per_task": dict(sorted(Counter(i["task_id"] for i in items).items())),
        "items": items,
    }


def save_manifest(manifest: dict[str, Any], path: str | Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(manifest, indent=2))


def load_manifest(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text())


def selection_for(manifest: dict[str, Any], task_id: str) -> list[dict[str, Any]]:
    return [i for i in manifest["items"] if i["task_id"] == task_id]
