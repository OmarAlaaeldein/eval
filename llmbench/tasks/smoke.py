"""A tiny offline task to check that the endpoint answers and scoring works end to end."""

from inspect_ai import Task, task
from inspect_ai.dataset import MemoryDataset, Sample
from inspect_ai.scorer import match
from inspect_ai.solver import generate, system_message

QUESTIONS = [
    ("What is 17 + 25?", "42"),
    ("What is 9 times 8?", "72"),
    ("What is 100 minus 37?", "63"),
    ("What is 144 divided by 12?", "12"),
    ("What is 15 squared?", "225"),
]


@task
def smoke() -> Task:
    return Task(
        dataset=MemoryDataset([Sample(input=q, target=a) for q, a in QUESTIONS]),
        solver=[system_message("Answer with the number only."), generate()],
        scorer=match(numeric=True),
    )
