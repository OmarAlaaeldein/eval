import inspect as pyinspect
import json
import subprocess
import sys
import textwrap
from pathlib import Path

import numpy as np
import pytest

from llmbench.tasks import gamedev_code as gc
from llmbench.tasks.cfdcodebench import REF, load_samples as cfd_code_samples, nmse, variable_score
from llmbench.tasks.cfdquery import load_samples as cfdquery_samples
from llmbench.tasks.gamedev_logic import TEMPLATES, make_cases, parse_answer


def test_cfdquery_has_90_questions_with_valid_answers():
    s = cfdquery_samples()
    assert len(s) == 90
    assert all(x.target in "ABCD"[: len(x.choices)] for x in s)


def test_cfdcodebench_references_exist_for_every_saved_variable():
    samples = cfd_code_samples()
    assert len(samples) == 24
    for x in samples:
        for var in x.metadata["save_values"]:
            assert (REF / f"{var}_{x.metadata['task']}.npy").exists()


def test_nmse_scoring_matches_cfdllmbench_rules():
    ref = np.load(REF / "u_2D_Burgers_Equation.npy")
    assert nmse(ref, ref) == 0 and variable_score(nmse(ref, ref)) == 1.0
    noisy = ref * 1.4  # NMSE = 0.16
    assert variable_score(nmse(ref, noisy)) == 0.5
    assert variable_score(nmse(ref, np.zeros_like(ref))) == 0.0
    coarse = ref[::2, ::2]  # prediction on a coarser grid is interpolated onto the reference grid
    assert nmse(ref, coarse) < 0.1
    with pytest.raises(ValueError):
        nmse(ref, np.full_like(ref, np.nan))


def test_gamedev_logic_cases_are_deterministic_and_parse():
    a, b = make_cases(16, 3), make_cases(16, 3)
    assert a == b and a != make_cases(16, 4)
    assert len({TEMPLATES[i % len(TEMPLATES)].__name__ for i in range(16)}) == 8
    assert parse_answer("so... \nANSWER: -1") == -1.0
    assert parse_answer("it is 12.5 then 45.438") == 45.438


def _run_tests(tmp_path: Path, name: str, code: str, tests: list) -> dict:
    (tmp_path / "solution.py").write_text(code)
    (tmp_path / "tests.json").write_text(json.dumps(tests))
    (tmp_path / "run_tests.py").write_text(gc.RUNNER.format(name=name))
    out = subprocess.run([sys.executable, "-I", "run_tests.py"], cwd=tmp_path, capture_output=True, text=True, timeout=60)
    return json.loads(out.stdout.strip().splitlines()[-1])


@pytest.mark.parametrize("problem", gc.build_tests(2027), ids=lambda p: p["name"])
def test_reference_passes_its_own_hidden_tests(tmp_path, problem):
    """The runner used in the sandbox accepts the reference implementation (our own code, run locally)."""
    src = "import math\nfrom collections import deque\n" + textwrap.dedent(pyinspect.getsource(getattr(gc, problem["name"])))
    r = _run_tests(tmp_path, problem["name"], src, problem["tests"])
    assert r["passed"] == r["total"] > 0


def test_wrong_solution_fails(tmp_path):
    p = next(x for x in gc.build_tests(2027) if x["name"] == "aabb_overlap")
    wrong = "def aabb_overlap(a, b):\n    return a[0] <= b[0] + b[2] and b[0] <= a[0] + a[2]\n"
    r = _run_tests(tmp_path, "aabb_overlap", wrong, p["tests"])
    assert r["passed"] < r["total"]
