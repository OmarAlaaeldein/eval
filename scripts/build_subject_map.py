"""Write data/subject_classes.csv: how each known subject value maps to classes.

The subject lists come from the installed harnesses (no downloads), so the mapping can be
reviewed before any dataset is fetched. Re-run after editing config/classes.yaml.
"""

import csv
import re
import sys
import typing
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from llmbench.classes import load_taxonomy  # noqa: E402


def lmeval_names(pattern: str) -> list[str]:
    from lm_eval.tasks import TaskManager

    rx = re.compile(pattern)
    return sorted(n for n in TaskManager().all_tasks if rx.fullmatch(n))


def subjects() -> dict[str, list[str]]:
    from inspect_evals.bbh.bbh import BBHDatasetRegistry
    from inspect_evals.bbq.bbq import BBQSubset
    from inspect_evals.math.utils import MathSubject

    bbh = sorted(BBHDatasetRegistry.get_all_subset_names())
    prox = sorted(n.split("mmlu_prox_lite_de_", 1)[1] for n in lmeval_names(r"mmlu_prox_lite_de_\w+"))
    return {
        "mmlu_pro": [p.replace("_", " ") for p in prox],  # MMLU-ProX keeps MMLU-Pro's 14 categories
        "gpqa_diamond": ["Physics", "Chemistry", "Biology"],
        "hle": ["Biology/Medicine", "Chemistry", "Computer Science/AI", "Engineering",
                "Humanities/Social Science", "Math", "Other", "Physics"],
        "mmlu_redux": lmeval_names(r"mmlu_redux_\w+_generative"),
        "bbh": bbh,
        "math": list(typing.get_args(MathSubject)),
        "bbq": list(typing.get_args(BBQSubset)),
        "mmlu_prox": lmeval_names(r"mmlu_prox_lite_de_\w+"),
        "include": lmeval_names(r"include_base_44_german_\w+"),
        "global_mmlu": lmeval_names(r"global_mmlu_(ar|de|es|fr|hi)"),
    }


def _names(group) -> list[str]:
    if isinstance(group, dict):
        return list(group)
    if isinstance(group, (list, tuple, set)):
        out = []
        for g in group:
            out.append(g if isinstance(g, str) else (g[0] if isinstance(g, (list, tuple)) else str(g)))
        return out
    return [str(group)]


def main() -> None:
    tax = load_taxonomy()
    out = ROOT / "data" / "subject_classes.csv"
    out.parent.mkdir(exist_ok=True)
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["task_id", "subject", "classes"])
        for task, subs in subjects().items():
            for s in subs:
                w.writerow([task, s, "|".join(tax.classify(task, s))])
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
