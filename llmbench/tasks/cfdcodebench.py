"""CFDCodeBench: write a Python solver for a CFD problem; its saved fields are compared with the reference.

Third-party prompts and reference outputs from CFDLLMBench (BSD-3-Clause), vendored in
data/cfdllmbench/. The model's code runs in a Docker sandbox with no network.

Scoring follows CFDLLMBench: per saved variable, NMSE = sum((ref - pred)^2) / sum(ref^2) after
interpolating the prediction onto the reference grid; 1 if NMSE < 0.1, 0.5 if NMSE < 0.3, else 0;
a missing or unreadable variable scores 0. The task score is the mean over variables.
(CFDLLMBench's extra convergence re-run is not done here.)
"""

from __future__ import annotations

import io
import json

import numpy as np
from inspect_ai import Task, task
from inspect_ai.dataset import MemoryDataset, Sample
from inspect_ai.scorer import Score, Target, mean, scorer, stderr
from inspect_ai.solver import TaskState, generate
from inspect_ai.util import sandbox as get_sandbox

from ._common import DATA, SANDBOX, extract_code

REF = DATA / "cfdllmbench" / "reference"


def nmse(ref: np.ndarray, pred: np.ndarray) -> float:
    from scipy.ndimage import zoom

    ref = np.asarray(ref, dtype=float)
    pred = np.asarray(pred, dtype=float)
    if ref.ndim == 1:
        ref = ref[:, None]
    if pred.ndim == 1:
        pred = pred[:, None]
    if pred.ndim != ref.ndim:
        pred = np.squeeze(pred)
        if pred.ndim == 1:
            pred = pred[:, None]
    if pred.shape != ref.shape:
        if pred.ndim != ref.ndim:
            raise ValueError(f"shape {pred.shape} can't be matched to {ref.shape}")
        pred = zoom(pred, np.array(ref.shape) / np.array(pred.shape), order=1)
    if not np.all(np.isfinite(pred)):
        raise ValueError("prediction has NaN or inf")
    denom = float(np.sum(ref ** 2))
    return float(np.sum((ref - pred) ** 2) / denom) if denom > 0 else float(np.sum(pred ** 2))


def variable_score(value: float) -> float:
    return 1.0 if value < 0.1 else 0.5 if value < 0.3 else 0.0


def load_samples() -> list[Sample]:
    prompts = json.loads((DATA / "cfdllmbench" / "prompts.json").read_text())["prompts"]
    tasks = json.loads((DATA / "cfdllmbench" / "PDE_TASK_QUESTION_ONLY.json").read_text())
    return [Sample(id=name, input=prompts[name], target=",".join(spec["save_values"]),
                   metadata={"task": name, "save_values": spec["save_values"]})
            for name, spec in tasks.items()]


@scorer(metrics=[mean(), stderr()])
def cfd_field_scorer(timeout: int = 600):
    async def score(state: TaskState, target: Target) -> Score:
        code = extract_code(state.output.completion)
        sb = get_sandbox()
        await sb.write_file("solution.py", code)
        try:
            run = await sb.exec(["python", "solution.py"], timeout=timeout)
        except TimeoutError:
            return Score(value=0.0, answer=code, explanation="timed out")
        if not run.success:
            return Score(value=0.0, answer=code, explanation=f"failed: {run.stderr[-500:]}")
        parts, notes = [], []
        for var in state.metadata["save_values"]:
            try:
                raw = await sb.read_file(f"{var}.npy", text=False)
                pred = np.load(io.BytesIO(raw), allow_pickle=False)
                ref = np.load(REF / f"{var}_{state.metadata['task']}.npy")
                e = nmse(ref, pred)
                parts.append(variable_score(e))
                notes.append(f"{var}: NMSE {e:.3g}")
            except Exception as ex:  # missing file, bad shape, NaN
                parts.append(0.0)
                notes.append(f"{var}: {type(ex).__name__}")
        return Score(value=float(np.mean(parts)), answer=code, explanation="; ".join(notes))

    return score


@task
def cfdcodebench(timeout: int = 600, sandbox: str = "docker") -> Task:
    """sandbox="local" runs the model's code directly on this machine (opt-in, see docs/extras.md)."""
    return Task(dataset=MemoryDataset(load_samples()), solver=generate(),
                scorer=cfd_field_scorer(timeout), sandbox=SANDBOX if sandbox == "docker" else sandbox)
