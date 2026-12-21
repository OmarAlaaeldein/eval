"""Load the run config and the task registry, and pick the tasks for a run."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TASKS = REPO_ROOT / "config" / "tasks.yaml"

AREAS = [
    "knowledge",
    "reasoning",
    "math",
    "coding",
    "agentic_coding",
    "tool_calling",
    "instruction_following",
    "long_context",
    "chat_quality",
    "safety",
    "multilingual",
    "rag",
    "factuality",
    "summarization",
    "writing",
    "structured_output",
    "vision",
    "simulation",
    "game_dev",
]


AREA_DESCRIPTIONS = {
    "knowledge": "Facts and expert knowledge across subjects (graduate-level science in GPQA).",
    "reasoning": "Multi-step logic and reading problems that need more than recall.",
    "math": "Grade-school to competition math with a single checkable answer.",
    "coding": "Writing a function that passes hidden unit tests.",
    "agentic_coding": "Fixing real GitHub issues in a full repository as an agent.",
    "tool_calling": "Choosing and filling function calls correctly, alone and in a conversation with a customer.",
    "instruction_following": "Obeying explicit format and content rules in the prompt.",
    "long_context": "Finding and using information spread across long inputs (thousands to tens of thousands of tokens).",
    "chat_quality": "Open-ended answers judged against a strong baseline (external for now).",
    "safety": "Refusing harmful requests without refusing harmless ones.",
    "multilingual": "Math, knowledge and reading comprehension in languages other than English.",
    "rag": "Answering from passages given in the prompt, and saying so when they hold no answer.",
    "factuality": "Short factual questions answered correctly, without making things up.",
    "summarization": "Summarizing long reports and meeting transcripts (ROUGE against references).",
    "writing": "Long-form writing across professional and creative domains, judged against per-task rubrics.",
    "structured_output": "Returning JSON that matches a given schema and the stated facts exactly.",
    "vision": "Reasoning over images, charts and diagrams (only for models that take images).",
    "simulation": "Computational fluid dynamics: theory questions and writing numerical PDE solvers.",
    "game_dev": "Game logic: physics steps, collisions, pathfinding, animation and game-system code.",
}


@dataclass
class TaskSpec:
    id: str
    area: str
    engine: str
    task: str | list[str]
    metric: str | list[str]
    chance: float = 0.0
    tiers: dict[str, int | None] = field(default_factory=dict)
    args: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
    requires: list[str] = field(default_factory=list)
    sample: str | None = None
    judge_arg: str | None = None
    fresh: bool = False
    source: str = ""
    source_url: str = ""
    local_ok: bool = False          # may run with enable: [local_code] instead of Docker
    sandbox_arg: str | None = None  # task argument that selects the sandbox type
    scoring: str = ""
    note: str = ""

    def limit_for(self, tier: str) -> int | None:
        return self.tiers.get(tier)

    def in_tier(self, tier: str) -> bool:
        return tier in self.tiers


@dataclass
class RunConfig:
    raw: dict[str, Any]

    @property
    def run(self) -> dict[str, Any]:
        return self.raw.get("run", {})

    @property
    def endpoint(self) -> dict[str, Any]:
        return self.raw.get("endpoint", {})

    @property
    def setup(self) -> dict[str, Any]:
        return self.raw.get("setup", {})

    @property
    def judge(self) -> dict[str, Any]:
        return self.raw.get("judge", {}) or {}

    @property
    def tier(self) -> str:
        return self.run.get("tier", "quick")

    def has_judge(self) -> bool:
        return bool(self.judge.get("base_url") and self.judge.get("model"))

    @property
    def enabled(self) -> set[str]:
        return set(self.raw.get("enable") or [])

    def available(self) -> set[str]:
        """Requirements this config can satisfy. Docker and local code are opt-in via `enable:`."""
        have = {e for e in self.enabled if e in ("docker", "local_code")}
        if self.has_judge():
            have.add("judge")
        if self.endpoint.get("supports_completions"):
            have.add("completions")
        if self.endpoint.get("tokenizer"):
            have.add("tokenizer")
        if self.endpoint.get("supports_vision"):
            have.add("vision")
        return have - set(self.raw.get("skip_requirements") or [])

    def runs_locally(self, spec: "TaskSpec") -> bool:
        """True when a Docker task will run its code directly on this machine (local_code opt-in)."""
        have = self.available()
        return "docker" in spec.requires and "docker" not in have and "local_code" in have and spec.local_ok


HINTS = {
    "docker": "needs Docker (add docker to enable: in the config)",
    "docker_or_local": "needs Docker (add docker to enable:, or local_code to run its code directly on this machine)",
    "judge": "needs a judge model (fill in judge: in the config)",
    "completions": "needs a /v1/completions endpoint with log-probabilities, e.g. vLLM or llama.cpp (supports_completions)",
    "tokenizer": "needs a Hugging Face tokenizer name (endpoint.tokenizer)",
    "vision": "needs a model that takes images (supports_vision)",
}


def requirement_met(req: str, have: set[str], spec: "TaskSpec") -> bool:
    if req.startswith("pkg:"):
        import importlib.util

        return importlib.util.find_spec(req[4:]) is not None
    if req == "docker":
        return "docker" in have or ("local_code" in have and spec.local_ok)
    return req in have


def hint(req: str, spec: "TaskSpec") -> str:
    if req.startswith("pkg:"):
        return f"needs the optional package {req[4:]} (see docs/extras.md)"
    if req == "docker" and spec.local_ok:
        return HINTS["docker_or_local"]
    return HINTS.get(req, f"needs {req}")


DEFAULT_CONFIG = REPO_ROOT / "config" / "default.yaml"


def resolve_config_path(path: str | Path | None) -> Path:
    """A config path as given, else relative to the repo, so commands work from any folder."""
    if not path:
        return DEFAULT_CONFIG
    p = Path(path)
    if p.exists() or p.is_absolute():
        return p
    alt = REPO_ROOT / p
    return alt if alt.exists() else p


def load_run_config(path: str | Path | None = None) -> RunConfig:
    p = resolve_config_path(path)
    if not p.exists():
        raise FileNotFoundError(f"Config file not found: {p}")
    with open(p, encoding="utf-8") as f:
        return RunConfig(yaml.safe_load(f) or {})


def load_tasks(path: str | Path = DEFAULT_TASKS) -> list[TaskSpec]:
    with open(resolve_config_path(path), encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    specs = []
    for t in data.get("tasks", []):
        spec = TaskSpec(**t)
        if spec.area not in AREAS:
            raise ValueError(f"task {spec.id}: unknown area {spec.area!r}")
        if spec.engine not in ("inspect", "lmeval"):
            raise ValueError(f"task {spec.id}: unknown engine {spec.engine!r}")
        specs.append(spec)
    ids = [s.id for s in specs]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise ValueError(f"duplicate task ids: {sorted(dupes)}")
    return specs


def plan(cfg: RunConfig, specs: list[TaskSpec], tier: str | None = None) -> tuple[list[TaskSpec], list[tuple[TaskSpec, str]]]:
    """Return (tasks to run, [(skipped task, reason)]) for the config's tier."""
    tier = tier or cfg.tier
    only = set(cfg.raw.get("only") or [])
    have = cfg.available()
    run, skipped = [], []
    for s in specs:
        if only and s.id not in only:
            continue
        if not s.in_tier(tier):
            continue
        missing = [r for r in s.requires if not requirement_met(r, have, s)]
        if missing:
            skipped.append((s, "; ".join(hint(r, s) for r in missing)))
            continue
        run.append(s)
    return run, skipped
