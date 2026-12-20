"""Run one task through Inspect AI against the local OpenAI-compatible endpoint."""

from __future__ import annotations

import os
from pathlib import Path
from statistics import mean
from typing import Any

from ..config import RunConfig, TaskSpec
from ..scoring import sample_value, to_float

# Inspect's "openai-api/<service>/<model>" provider reads <SERVICE>_BASE_URL and
# <SERVICE>_API_KEY, so the model under test and the judge get separate services.
MODEL_SERVICE = "llmbenchmodel"  # not "llmbench": LLMBENCH_BASE_URL is the user-facing setting
JUDGE_SERVICE = "llmbenchjudge"


def model_string(cfg: RunConfig) -> str:
    ep = cfg.endpoint
    os.environ[f"{MODEL_SERVICE.upper()}_BASE_URL"] = ep["base_url"].rstrip("/")
    os.environ[f"{MODEL_SERVICE.upper()}_API_KEY"] = str(ep.get("api_key") or "local")
    return f"openai-api/{MODEL_SERVICE}/{ep['model']}"


def judge_string(cfg: RunConfig) -> str | None:
    if not cfg.has_judge():
        return None
    j = cfg.judge
    os.environ[f"{JUDGE_SERVICE.upper()}_BASE_URL"] = j["base_url"].rstrip("/")
    os.environ[f"{JUDGE_SERVICE.upper()}_API_KEY"] = str(j.get("api_key") or "local")
    return f"openai-api/{JUDGE_SERVICE}/{j['model']}"


def _as_inspect_id(x: str) -> str | int:
    return int(x) if isinstance(x, str) and x.isdigit() else x


def run_inspect(spec: TaskSpec, cfg: RunConfig, out_dir: Path, task_override: Any = None,
                selection: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    from inspect_ai import eval as inspect_eval

    model = model_string(cfg)
    judge = judge_string(cfg)
    # One judge fills every judging role: graders, a second grader (HLE), and tau2's simulated customer.
    roles = {"grader": judge, "grader_2": judge, "user": judge} if judge else None

    task_args = dict(spec.args)
    if spec.judge_arg and judge:
        task_args[spec.judge_arg] = judge
    if cfg.runs_locally(spec):
        # opt-in: the task's code runs directly on this machine in a temp dir, not in Docker
        task_args[spec.sandbox_arg or "sandbox"] = "local"

    ep = cfg.endpoint
    task_obj: Any = task_override
    if task_obj is None and isinstance(spec.task, str) and spec.task.startswith("llmbench:"):
        # tasks shipped in this repo, e.g. "llmbench:structured_output"
        import importlib

        name = spec.task.split(":", 1)[1]
        task_obj = getattr(importlib.import_module(f"llmbench.tasks.{name}"), name)(**task_args)
        task_args = {}
    logs = inspect_eval(
        task_obj if task_obj is not None else spec.task,
        model=model,
        model_roles=roles,
        task_args=task_args,
        limit=None if selection else spec.limit_for(cfg.tier),
        sample_id=[_as_inspect_id(i["sample_id"]) for i in selection] if selection else None,
        log_dir=str(out_dir / "inspect_logs"),
        display="plain",
        max_connections=int(cfg.run.get("max_connections", 4)),
        temperature=float(ep.get("temperature", 0.0)),
        max_tokens=int(ep.get("max_tokens", 4096)),
        seed=int(cfg.run.get("seed", 1234)),
        fail_on_error=0.1,  # allow up to 10% of samples to error
    )
    log = logs[0]
    if log.status != "success":
        err = getattr(log, "error", None)
        raise RuntimeError(f"Inspect run for {spec.id} ended with status {log.status}: {err}")

    samples: list[float] = []
    sample_scores: dict[str, float] = {}
    for s in log.samples or []:
        if not s.scores:
            continue
        first = next(iter(s.scores.values()))
        v = sample_value(first.value, spec.sample)
        if v is not None:
            samples.append(v)
            sample_scores[str(s.id)] = v

    metric_value = None
    if log.results and log.results.scores:
        m = log.results.scores[0].metrics.get(spec.metric if isinstance(spec.metric, str) else "")
        if m is not None:
            metric_value = to_float(m.value)

    if samples:
        raw = 100 * mean(samples)
    elif metric_value is not None:
        raw = metric_value * 100 if metric_value <= 1 else metric_value
    else:
        raise RuntimeError(f"No scores found for {spec.id}")

    return {
        "id": spec.id,
        "area": spec.area,
        "engine": "inspect",
        "task": spec.task,
        "raw": raw,
        "chance": spec.chance,
        "samples": samples or None,
        "sample_scores": sample_scores or None,
        "stderr": None,
        "n": len(samples) if samples else (log.results.total_samples if log.results else None),
        "harness_metric": {spec.metric if isinstance(spec.metric, str) else "metric": metric_value},
        "fresh": spec.fresh,
        "log_file": getattr(log, "location", None),
    }
