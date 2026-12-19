"""CFDQuery: 90 graduate-level multiple-choice questions on computational fluid dynamics.

Third-party data from CFDLLMBench (BSD-3-Clause), vendored in data/cfdllmbench/.
"""

from __future__ import annotations

import json

from inspect_ai import Task, task
from inspect_ai.dataset import MemoryDataset, Sample
from inspect_ai.scorer import choice
from inspect_ai.solver import multiple_choice

from ._common import DATA


def load_samples() -> list[Sample]:
    data = json.loads((DATA / "cfdllmbench" / "CFDQuery.json").read_text())["CFD QA"]
    samples = []
    for q in data:
        opts = sorted(q["options"], key=lambda o: o["option_index"])
        letter = "ABCDEFGH"[[o["option_index"] for o in opts].index(q["correct_option_index"])]
        samples.append(Sample(id=f"cfdquery-{q['question_index']}", input=q["question_content"],
                              choices=[o["option_content"] for o in opts], target=letter))
    return samples


@task
def cfdquery() -> Task:
    return Task(dataset=MemoryDataset(load_samples()), solver=multiple_choice(), scorer=choice())
