"""Question classes: the taxonomy in config/classes.yaml and the rules that tag each question."""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .config import REPO_ROOT, TaskSpec

DEFAULT_CLASSES = REPO_ROOT / "config" / "classes.yaml"
TASK_CSV = REPO_ROOT / "data" / "task_classes.csv"
INDEX_CSV = REPO_ROOT / "data" / "question_index.csv"
INDEX_FIELDS = ["task_id", "sample_id", "subtask", "split", "subject", "classes", "difficulty"]


@dataclass
class TaskClassRule:
    always: list[str] = field(default_factory=list)
    default: list[str] = field(default_factory=list)
    subject_field: str | None = None
    difficulty_field: str | None = None


@dataclass
class Taxonomy:
    classes: dict[str, str]
    rules: list[tuple[re.Pattern[str], list[str]]]
    tasks: dict[str, TaskClassRule]

    def classify(self, task_id: str, subject: str | None = None) -> list[str]:
        rule = self.tasks.get(task_id, TaskClassRule())
        out = list(rule.always)
        matched: list[str] = []
        if subject:
            s = str(subject).lower()
            for pattern, cls in self.rules:
                if pattern.search(s):
                    matched += cls
        out += matched or rule.default
        seen: list[str] = []
        for c in out:
            if c not in seen:
                seen.append(c)
        if not seen:
            raise ValueError(f"no class for task {task_id!r} subject {subject!r}")
        return seen


def load_taxonomy(path: str | Path = DEFAULT_CLASSES) -> Taxonomy:
    data = yaml.safe_load(Path(path).read_text())
    classes = data["classes"]
    rules = [(re.compile(r["match"]), list(r["classes"])) for r in data.get("rules", [])]
    tasks = {k: TaskClassRule(**(v or {})) for k, v in (data.get("tasks") or {}).items()}
    for name, cls in [(f"rule {p.pattern[:30]}", c) for p, c in rules] + [
        (t, r.always + r.default) for t, r in tasks.items()
    ]:
        unknown = [c for c in cls if c not in classes]
        if unknown:
            raise ValueError(f"{name}: unknown classes {unknown}")
    return Taxonomy(classes, rules, tasks)


def write_task_csv(specs: list[TaskSpec], tax: Taxonomy, path: Path = TASK_CSV) -> None:
    """One row per task: its area, the classes it always carries, and where per-question classes come from."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["task_id", "area", "engine", "always_classes", "default_classes", "subject_field",
                    "possible_classes", "source", "source_url"])
        for s in specs:
            r = tax.tasks.get(s.id)
            if r is None:
                raise ValueError(f"task {s.id} has no entry in classes.yaml")
            possible = list(r.always) + list(r.default)
            if r.subject_field or s.engine == "lmeval":
                possible += [c for _, cls in tax.rules for c in cls]
            uniq = sorted(set(possible), key=possible.index)
            w.writerow([s.id, s.area, s.engine, "|".join(r.always), "|".join(r.default),
                        r.subject_field or ("subtask name" if s.engine == "lmeval" else ""),
                        "|".join(uniq), s.source, s.source_url])


def read_index(path: str | Path = INDEX_CSV) -> list[dict[str, Any]]:
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["classes"] = [c for c in r["classes"].split("|") if c]
    return rows


def write_index(rows: list[dict[str, Any]], path: str | Path = INDEX_CSV) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=INDEX_FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({**{k: r.get(k, "") for k in INDEX_FIELDS}, "classes": "|".join(r["classes"])})
