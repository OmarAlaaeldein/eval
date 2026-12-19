"""End-to-end checks against a fake OpenAI-compatible server (no GPU, no downloads)."""

import pytest

from llmbench.config import RunConfig, TaskSpec
from llmbench.meter import run_meter

from .fake_server import start


@pytest.fixture(scope="module")
def url():
    # One server for the module: Inspect reuses its HTTP client per model name within a process.
    srv, base = start()
    yield base
    srv.shutdown()


def _cfg(base_url: str, tmp_path) -> RunConfig:
    return RunConfig({
        "run": {"name": "test", "tier": "quick", "output_dir": str(tmp_path), "max_connections": 2},
        "endpoint": {"base_url": base_url, "model": "fake", "api_key": "x", "max_tokens": 64},
        "setup": {}, "judge": {},
    })


def test_smoke_task_through_inspect(url, tmp_path):
    from llmbench.runners import run_inspect
    from llmbench.tasks.smoke import smoke

    cfg = _cfg(url, tmp_path)
    spec = TaskSpec(id="smoke", area="math", engine="inspect", task="smoke", metric="accuracy", tiers={"quick": None})
    res = run_inspect(spec, cfg, tmp_path, task_override=smoke())
    assert res["raw"] == 100.0
    assert res["n"] == 5


def test_meter_reads_streaming_speed(url, tmp_path):
    res = run_meter(_cfg(url, tmp_path), repeats=1, max_tokens=16)
    for v in res["per_prompt"].values():
        assert v["ttft_s"] is not None and v["ttft_s"] >= 0
        assert v["decode_tok_per_s"] and v["decode_tok_per_s"] > 0


def test_repo_task_runs_through_registry_path(url, tmp_path):
    """A task named "llmbench:<module>" is loaded from llmbench/tasks and scored."""
    from llmbench.runners import run_inspect

    cfg = _cfg(url, tmp_path)
    spec = TaskSpec(id="structured_output", area="structured_output", engine="inspect",
                    task="llmbench:structured_output", metric="accuracy",
                    args={"n": 6, "seed": 1}, tiers={"quick": None})
    res = run_inspect(spec, cfg, tmp_path)
    assert res["n"] == 6
    assert res["raw"] == 0.0  # the fake server doesn't write JSON


def test_manifest_run_scores_by_class(url, tmp_path):
    """Run only the sampled questions and score them per class."""
    import json

    from llmbench.class_report import class_scores
    from llmbench.classes import load_taxonomy
    from llmbench.index import build_rows
    from llmbench.runners import run_inspect
    from llmbench.sampler import sample

    tax = load_taxonomy()
    spec = TaskSpec(id="structured_output", area="structured_output", engine="inspect",
                    task="llmbench:structured_output", metric="accuracy", args={"n": 20, "seed": 5},
                    tiers={"quick": None})
    index = build_rows(spec, tax)
    m = sample(index, {"structured_output": 1}, 7, seed=2)
    sel = m["items"]
    res = run_inspect(spec, _cfg(url, tmp_path), tmp_path, selection=sel)
    assert res["n"] == 7
    assert set(res["sample_scores"]) == {i["sample_id"] for i in sel}
    (tmp_path / "raw").mkdir()
    (tmp_path / "raw" / "structured_output.json").write_text(json.dumps(res))
    cs = class_scores(tmp_path, m)
    assert cs["classes"]["structured_output"]["n"] == 7
    assert cs["overall_weighted"] == 0.0


@pytest.mark.parametrize("name,args,n", [("cfdquery", {}, 5), ("gamedev_logic", {"n": 8, "seed": 1}, 8)])
def test_new_offline_tasks_run_through_inspect(url, tmp_path, name, args, n):
    from llmbench.runners import run_inspect

    spec = TaskSpec(id=name, area="x", engine="inspect", task=f"llmbench:{name}", metric="accuracy",
                    args=args, tiers={"quick": n})
    res = run_inspect(spec, _cfg(url, tmp_path), tmp_path)
    assert res["n"] == n and 0 <= res["raw"] <= 100
