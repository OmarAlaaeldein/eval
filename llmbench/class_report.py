"""Score a run by class, using the sample manifest it was run with.

Each drawn question counts once, for the class it was credited to. A question's value is
rescaled by its task's chance level (so random guessing is 0), class scores get 95%
bootstrap intervals, and the overall score weights classes by the manifest's weights.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from statistics import mean
from typing import Any

from .scoring import bootstrap_ci


def _rescale01(v: float, chance: float) -> float:
    c = chance / 100.0
    return (v - c) / (1 - c) if c < 1 else 0.0


def class_scores(run_dir: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    results: dict[str, dict[str, Any]] = {}
    for p in (run_dir / "raw").glob("*.json"):
        r = json.loads(p.read_text())
        if "error" not in r:
            results[r["id"]] = r
    per_class: dict[str, list[float]] = {}
    expected: dict[str, int] = {}
    for item in manifest["items"]:
        c = item["credited_class"]
        expected[c] = expected.get(c, 0) + 1
        r = results.get(item["task_id"])
        if not r or not r.get("sample_scores"):
            continue
        v = r["sample_scores"].get(str(item["sample_id"]))
        if v is None:
            continue
        per_class.setdefault(c, []).append(_rescale01(float(v), float(r.get("chance", 0.0))))

    weights = manifest["settings"]["weights"]
    classes = {}
    for c in sorted(expected):
        vals = per_class.get(c, [])
        if vals:
            lo, hi = bootstrap_ci(vals)
            score = max(0.0, 100 * mean(vals))
            classes[c] = {"score": score, "ci": (max(0.0, lo), max(0.0, hi)), "n": len(vals),
                          "expected": expected[c], "weight": weights.get(c, 0)}
        else:
            classes[c] = {"score": None, "ci": (None, None), "n": 0, "expected": expected[c],
                          "weight": weights.get(c, 0)}
    scored = {c: v for c, v in classes.items() if v["score"] is not None and v["weight"] > 0}
    wsum = sum(v["weight"] for v in scored.values())
    overall = sum(v["score"] * v["weight"] for v in scored.values()) / wsum if wsum else math.nan
    return {"overall_weighted": overall, "classes": classes,
            "missing_classes": [c for c, v in classes.items() if v["score"] is None]}


def render(cs: dict[str, Any]) -> str:
    def f(x: Any) -> str:
        return "-" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.1f}"

    lines = ["## Scores by class", "",
             f"**Weighted overall: {f(cs['overall_weighted'])}** (classes weighted as in the sample manifest)", "",
             "| Class | Weight | Score | 95% interval | Questions scored / drawn |", "| --- | --- | --- | --- | --- |"]
    for c, v in cs["classes"].items():
        lo, hi = v["ci"]
        lines.append(f"| {c} | {v['weight']} | {f(v['score'])} | {f(lo)} to {f(hi)} | {v['n']} / {v['expected']} |")
    if cs["missing_classes"]:
        lines += ["", "No scored questions for: " + ", ".join(cs["missing_classes"])
                  + ". Their tasks were skipped, failed, or don't record per-question scores."]
    return "\n".join(lines) + "\n"
