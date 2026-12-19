from pathlib import Path

import yaml

from llmbench.config import DEFAULT_TASKS, RunConfig, load_run_config, load_tasks, plan

ROOT = Path(__file__).resolve().parent.parent


def test_registry_loads_and_every_task_has_a_tier():
    specs = load_tasks(DEFAULT_TASKS)
    assert len(specs) >= 15
    for s in specs:
        assert s.tiers, s.id
        assert 0 <= s.chance < 100


def test_quick_tier_skips_judge_and_completions_tasks_by_default():
    cfg = load_run_config(ROOT / "config" / "default.yaml")
    run, skipped = plan(cfg, load_tasks())
    ids = {s.id for s in run}
    assert "mmlu_pro" in ids and "ifeval" in ids
    assert "xstest" in {s.id for s, _ in skipped}  # needs a judge


def test_full_tier_with_everything_runs_all_tasks():
    raw = yaml.safe_load((ROOT / "config" / "default.yaml").read_text())
    raw["run"]["tier"] = "full"
    raw["judge"] = {"base_url": "http://x/v1", "model": "j"}
    raw["endpoint"]["supports_completions"] = True
    raw["endpoint"]["supports_vision"] = True
    run, skipped = plan(RunConfig(raw), load_tasks())
    assert not skipped
    assert len(run) == len(load_tasks())


def test_readme_task_table_matches_registry():
    from llmbench.report import task_table

    readme = (ROOT / "README.md").read_text()
    start, end = "<!-- tasks:start -->", "<!-- tasks:end -->"
    assert start in readme and end in readme
    block = readme.split(start)[1].split(end)[0].strip()
    assert block == task_table(load_tasks()).strip(), "README task table is stale: run scripts/update_readme.py"


def test_every_task_is_credited():
    credits = (ROOT / "CREDITS.md").read_text()
    for s in load_tasks():
        assert f"| {s.id} |" in credits, f"{s.id} missing from CREDITS.md"
        assert s.source_url, f"{s.id} has no source_url"
