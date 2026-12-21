"""Write scores.json and a Markdown report for a run, and compare runs."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from .scoring import aggregate


def load_results(run_dir: Path) -> list[dict[str, Any]]:
    out = []
    for p in sorted((run_dir / "raw").glob("*.json")):
        r = json.loads(p.read_text())
        if "error" not in r:
            out.append(r)
    return out


def _fmt(x: float | None, digits: int = 1) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "-"
    return f"{x:.{digits}f}"


def score_run(run_dir: Path) -> dict[str, Any]:
    results = load_results(run_dir)
    agg = aggregate(results)
    meta_path = run_dir / "run.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    meter_path = run_dir / "meter.json"
    meter = json.loads(meter_path.read_text()) if meter_path.exists() else None
    errors = []
    for p in sorted((run_dir / "raw").glob("*.json")):
        r = json.loads(p.read_text())
        if "error" in r:
            errors.append({"id": r["id"], "error": r["error"]})
    scores = {**agg, "meta": meta, "meter": meter, "errors": errors}
    text = render_markdown(scores)
    manifest_path = run_dir / "manifest.json"
    if manifest_path.exists():
        from .class_report import class_scores, render

        scores["by_class"] = class_scores(run_dir, json.loads(manifest_path.read_text()))
        text += "\n" + render(scores["by_class"])
    (run_dir / "scores.json").write_text(json.dumps(scores, indent=2, default=str))
    (run_dir / "report.md").write_text(text)
    return scores


def render_markdown(s: dict[str, Any]) -> str:
    meta = s.get("meta", {})
    ep = meta.get("endpoint", {})
    setup = meta.get("setup", {})
    lines = [
        f"# {meta.get('run', {}).get('name', 'run')}",
        "",
        f"Model `{ep.get('model', '?')}` on {setup.get('engine', '?')} {setup.get('engine_version', '')}, "
        f"{setup.get('quantization', '?')}, context {setup.get('context_length', '?')}, "
        f"thinking {'on' if setup.get('thinking') else 'off'}. Tier: {meta.get('run', {}).get('tier', '?')}.",
        "",
        f"**Overall: {_fmt(s['overall'])}** (mean of area scores, 0 = chance, 100 = perfect)",
        "",
        "| Area | Score | Tasks |",
        "| --- | --- | --- |",
    ]
    for area, a in s["areas"].items():
        lines.append(f"| {area} | {_fmt(a['score'])} | {', '.join(a['tasks'])} |")
    lines += ["", "| Task | Area | Raw % | Score | 95% interval | n |", "| --- | --- | --- | --- | --- | --- |"]
    for t in s["tasks"]:
        lo, hi = t["ci"]
        lines.append(
            f"| {t['id']}{' (fresh)' if t['fresh'] else ''} | {t['area']} | {_fmt(t['raw'])} | "
            f"{_fmt(t['score'])} | {_fmt(lo)} to {_fmt(hi)} | {t['n'] or '-'} |"
        )
    fvs = s.get("fresh_vs_static", {})
    if fvs.get("fresh") is not None:
        lines += ["", f"Fresh tasks average {_fmt(fvs['fresh'])}; static tasks average {_fmt(fvs['static'])}. "
                      "A large gap in favour of static tasks hints at contamination."]
    m = s.get("meter")
    if m:
        lines += ["", "## Local cost", "", "| Prompt | Time to first token (s) | Decode tokens/s |", "| --- | --- | --- |"]
        for name, v in m["per_prompt"].items():
            lines.append(f"| {name} | {_fmt(v['ttft_s'], 2)} | {_fmt(v['decode_tok_per_s'])} |")
        if m.get("gpu"):
            g = m["gpu"]
            lines += ["", f"Peak GPU memory {_fmt(g['peak_mem_mib'], 0)} MiB, average power {_fmt(g['avg_power_w'], 0)} W, "
                          f"{_fmt(g['energy_j_per_output_token'], 2)} J per output token."]
    if s.get("errors"):
        lines += ["", "## Tasks that failed", ""] + [f"- {e['id']}: {e['error']}" for e in s["errors"]]
    if meta.get("skipped"):
        lines += ["", "## Tasks skipped", ""] + [f"- {k}: {v}" for k, v in meta["skipped"].items()]
    return "\n".join(lines) + "\n"


def compare(run_dirs: list[Path]) -> str:
    runs = []
    for d in run_dirs:
        p = d / "scores.json"
        s = json.loads(p.read_text()) if p.exists() else score_run(d)
        runs.append((s.get("meta", {}).get("run", {}).get("name", d.name), s))
    areas = sorted({a for _, s in runs for a in s["areas"]})
    head = "| Area | " + " | ".join(n for n, _ in runs) + " |"
    sep = "| --- |" + " --- |" * len(runs)
    rows = [head, sep, "| **overall** | " + " | ".join(_fmt(s["overall"]) for _, s in runs) + " |"]
    for a in areas:
        rows.append(f"| {a} | " + " | ".join(_fmt(s["areas"].get(a, {}).get("score")) for _, s in runs) + " |")
    return "\n".join(rows) + "\n"


def task_table(specs: list, link_base: str = "") -> str:
    """Markdown summary of the task registry: counts, areas and every task.

    link_base is put before repo-relative source links, e.g. "../" for a page in docs/.
    """
    from .config import AREA_DESCRIPTIONS, AREAS

    by_area: dict[str, list] = {}
    for s in specs:
        by_area.setdefault(s.area, []).append(s)
    tiers = ("quick", "standard", "full")
    counts = {t: sum(1 for s in specs if s.in_tier(t)) for t in tiers}

    def tier_cell(s) -> str:
        parts = []
        for t in tiers:
            if s.in_tier(t):
                lim = s.limit_for(t)
                parts.append(f"{t} ({lim if lim is not None else 'all'})")
        return ", ".join(parts)

    lines = [
        f"**{len(specs)} tasks in {len(by_area)} scored areas.** "
        f"Quick tier runs {counts['quick']} of them, standard {counts['standard']}, full all {counts['full']}. "
        "Vision tasks run only for models that take images. Chat quality is added from external tools for now "
        "(`llmbench add-score`), and local cost (speed, memory, power) is measured separately and never mixed "
        "into the score.",
        "",
        "Numbers in brackets are how many questions the tier samples from that task; \"all\" means the full set.",
        "",
        "### Areas",
        "",
        "| Area | What it measures | Tasks |",
        "| --- | --- | --- |",
    ]
    for area in AREAS:
        names = ", ".join(s.id for s in by_area.get(area, [])) or {
            "chat_quality": "external: Arena-Hard-Auto v2, MT-Bench",
            "rag": "planned",
        }.get(area, "-")
        lines.append(f"| {area} | {AREA_DESCRIPTIONS[area]} | {names} |")
    lines += [
        "| local_cost | Time to first token, decode speed, peak GPU memory, energy per token. | `llmbench meter` |",
        "",
        "### All tasks",
        "",
        "| # | Task | Area | Source | Scoring | Needs | Tiers (questions) | Notes |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    n = 0
    for area in AREAS:
        for s in by_area.get(area, []):
            n += 1
            needs = ", ".join(s.requires) or "-"
            fresh = " (fresh)" if s.fresh else ""
            url = s.source_url if "://" in s.source_url else link_base + s.source_url
            src = f"[{s.source}]({url})" if s.source_url else s.source
            lines.append(f"| {n} | {s.id}{fresh} | {area} | {src} | {s.scoring} | {needs} | {tier_cell(s)} | {s.note or '-'} |")
    return "\n".join(lines) + "\n"
