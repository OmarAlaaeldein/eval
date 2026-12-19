"""Run one task (or a list of subtasks) through lm-evaluation-harness against the endpoint."""

from __future__ import annotations

from pathlib import Path
from statistics import mean
from typing import Any

from ..config import RunConfig, TaskSpec


def model_args(cfg: RunConfig, completions: bool) -> tuple[str, str]:
    ep = cfg.endpoint
    base = ep["base_url"].rstrip("/")
    url = f"{base}/completions" if completions else f"{base}/chat/completions"
    parts = [
        f"model={ep['model']}",
        f"base_url={url}",
        f"num_concurrent={int(cfg.run.get('max_connections', 4))}",
        "max_retries=3",
    ]
    if ep.get("tokenizer"):
        parts += ["tokenizer_backend=huggingface", f"tokenizer={ep['tokenizer']}"]
    else:
        parts.append("tokenizer_backend=None")
    name = "local-completions" if completions else "local-chat-completions"
    return name, ",".join(parts)


def _metric_keys(spec: TaskSpec) -> list[str]:
    return [spec.metric] if isinstance(spec.metric, str) else list(spec.metric)


def run_lmeval(spec: TaskSpec, cfg: RunConfig, out_dir: Path,
               selection: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    import lm_eval

    completions = bool(cfg.endpoint.get("supports_completions"))
    name, margs = model_args(cfg, completions)
    tasks = [spec.task] if isinstance(spec.task, str) else list(spec.task)

    chosen: dict[str, list[int]] | None = None
    if selection:
        chosen = {}
        for item in selection:  # sample ids look like "<subtask>:<doc index>"
            sub, _, idx = item["sample_id"].rpartition(":")
            chosen.setdefault(sub, []).append(int(idx))
    out = lm_eval.simple_evaluate(
        model=name,
        model_args=margs,
        tasks=tasks,
        limit=None if chosen else spec.limit_for(cfg.tier),
        samples=chosen,
        log_samples=True,
        apply_chat_template=not completions,
        random_seed=int(cfg.run.get("seed", 1234)),
        metadata=spec.metadata or None,
        gen_kwargs=f"temperature={float(cfg.endpoint.get('temperature', 0.0))}",
    )
    results = out["results"]
    keys = _metric_keys(spec)

    values, stderrs, samples = [], [], []
    for t in tasks:
        r = results.get(t, {})
        for k in keys:
            metric, _, flt = k.partition(",")
            if k in r and isinstance(r[k], (int, float)):
                values.append(float(r[k]))
                se = r.get(f"{metric}_stderr,{flt}")
                if isinstance(se, (int, float)):
                    stderrs.append(float(se))
            else:
                # Group tasks (e.g. RULER) may report some metrics only on their subtasks.
                sub = [float(v[k]) for name, v in results.items()
                       if name != t and isinstance(v.get(k), (int, float))]
                if sub:
                    values.append(mean(sub))

    base_metric = keys[0].partition(",")[0]
    sample_scores: dict[str, float] = {}
    for sub, docs in (out.get("samples") or {}).items():  # leaf subtasks, including group members
        for s in docs:
            v = s.get(base_metric)
            if isinstance(v, (int, float, bool)):
                samples.append(float(v))
                sample_scores[f"{sub}:{s.get('doc_id')}"] = float(v)

    if not values:
        raise RuntimeError(f"lm-eval returned none of {keys} for {tasks}; got {list(results)}")

    raw = mean(values)
    raw = raw * 100 if raw <= 1 else raw
    stderr = None
    if stderrs:
        se = mean(stderrs)
        stderr = se * 100 if se <= 1 else se

    (out_dir / "lmeval").mkdir(parents=True, exist_ok=True)
    return {
        "id": spec.id,
        "area": spec.area,
        "engine": "lmeval",
        "task": tasks,
        "raw": raw,
        "chance": spec.chance,
        "samples": samples if len(samples) >= 10 else None,
        "sample_scores": sample_scores or None,
        "stderr": stderr,
        "n": len(samples) or None,
        "harness_metric": {"/".join(keys): raw},
        "fresh": spec.fresh,
    }
