"""Build data/question_index.csv: one row per question with its classes.

This loads every task's dataset, so it needs internet access (Hugging Face and the
benchmarks' own hosts) the first time. Run it on your machine:

    llmbench build-index                    # all tasks
    llmbench build-index --only mmlu_pro hle
"""

from __future__ import annotations

from typing import Any, Callable

from .classes import Taxonomy
from .config import TaskSpec


def _inspect_samples(spec: TaskSpec) -> list[tuple[str, dict[str, Any], str]]:
    """(sample_id, metadata, subtask) for every sample of an Inspect task."""
    if isinstance(spec.task, str) and spec.task.startswith("llmbench:"):
        import importlib

        name = spec.task.split(":", 1)[1]
        task = getattr(importlib.import_module(f"llmbench.tasks.{name}"), name)(**spec.args)
    else:
        from inspect_ai._eval.loader import load_tasks

        task = load_tasks([spec.task], task_args=dict(spec.args))[0]
    return [(str(s.id), dict(s.metadata or {}), "") for s in task.dataset]


def _lmeval_samples(spec: TaskSpec) -> list[tuple[str, dict[str, Any], str]]:
    """(subtask:doc_index, {}, subtask) for every document of every lm-eval subtask."""
    from lm_eval.tasks import TaskManager

    names = [spec.task] if isinstance(spec.task, str) else list(spec.task)
    loaded = TaskManager(metadata=spec.metadata or None).load(names)
    leaves: list[Any] = []

    def walk(x: Any) -> None:
        if hasattr(x, "eval_docs"):
            leaves.append(x)
        elif hasattr(x, "values"):
            for v in x.values():
                walk(v)
        elif isinstance(x, (list, tuple)):
            for v in x:
                walk(v)

    walk(loaded)
    out = []
    for t in leaves:
        name = t.config.task
        for i, _ in enumerate(t.eval_docs):
            out.append((f"{name}:{i}", {}, name))
    return out


def build_rows(spec: TaskSpec, tax: Taxonomy,
               loader: Callable[[TaskSpec], list[tuple[str, dict[str, Any], str]]] | None = None) -> list[dict[str, Any]]:
    rule = tax.tasks.get(spec.id)
    if loader is None:
        loader = _inspect_samples if spec.engine == "inspect" else _lmeval_samples
    rows = []
    for sample_id, meta, subtask in loader(spec):
        if rule and rule.subject_field == "_id":
            subject = sample_id
        elif rule and rule.subject_field:
            subject = str(meta.get(rule.subject_field, "") or "")
        else:
            subject = subtask
        difficulty = str(meta.get(rule.difficulty_field, "")) if rule and rule.difficulty_field else ""
        rows.append({
            "task_id": spec.id,
            "sample_id": sample_id,
            "subtask": subtask,
            "split": "test",
            "subject": subject,
            "classes": tax.classify(spec.id, subject or None),
            "difficulty": difficulty,
        })
    return rows
