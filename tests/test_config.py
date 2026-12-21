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
    assert "mmlu_pro" in ids and "structured_output" in ids
    skipped_ids = {s.id for s, _ in skipped}
    assert {"xstest", "humaneval"} <= skipped_ids  # judge and Docker are opt-in


def test_full_tier_with_everything_runs_all_tasks():
    raw = yaml.safe_load((ROOT / "config" / "default.yaml").read_text())
    raw["run"]["tier"] = "full"
    raw["judge"] = {"base_url": "http://x/v1", "model": "j"}
    raw["endpoint"]["supports_completions"] = True
    raw["endpoint"]["supports_vision"] = True
    raw["endpoint"]["tokenizer"] = "Qwen/Qwen2.5-7B-Instruct"
    raw["enable"] = ["docker"]
    run, skipped = plan(RunConfig(raw), load_tasks())
    assert all(any(r.startswith("pkg:") for r in s.requires) for s, _ in skipped)
    assert len(run) + len(skipped) == len(load_tasks())


def test_default_config_needs_no_docker_judge_or_images():
    cfg = load_run_config(ROOT / "config" / "default.yaml")
    for tier in ("offline", "quick", "standard", "full"):
        run, skipped = plan(cfg, load_tasks(), tier)
        assert not any(r in ("docker", "judge", "vision") for s in run for r in s.requires), tier
        assert all(why for _, why in skipped)
    offline, _ = plan(cfg, load_tasks(), "offline")
    assert {s.id for s in offline} == {"structured_output", "gamedev_logic", "cfdquery"}


def test_local_code_opt_in_only_unlocks_local_ok_tasks():
    raw = yaml.safe_load((ROOT / "config" / "default.yaml").read_text())
    raw["enable"] = ["local_code"]
    cfg = RunConfig(raw)
    run, skipped = plan(cfg, load_tasks(), "full")
    ids = {s.id for s in run}
    assert {"humaneval", "cfdcodebench", "gamedev_code"} <= ids
    assert "swe_bench_verified_mini" not in ids and "agent_bench_os" not in ids and "mbpp" not in ids
    assert all(cfg.runs_locally(s) for s in run if "docker" in s.requires)


def test_task_table_matches_registry():
    from llmbench.report import task_table

    readme = (ROOT / "docs" / "tasks.md").read_text()
    start, end = "<!-- tasks:start -->", "<!-- tasks:end -->"
    assert start in readme and end in readme
    block = readme.split(start)[1].split(end)[0].strip()
    assert block == task_table(load_tasks(), link_base="../").strip(), "docs/tasks.md task table is stale: run scripts/update_readme.py"


def test_every_task_is_credited():
    credits = (ROOT / "CREDITS.md").read_text()
    for s in load_tasks():
        assert f"| {s.id} |" in credits, f"{s.id} missing from CREDITS.md"
        assert s.source_url, f"{s.id} has no source_url"


def test_readme_counts_match_registry():
    import re

    specs = load_tasks()
    m = re.search(r"<!-- counts -->\*\*(\d+) tasks in (\d+) areas\*\*<!-- /counts -->", (ROOT / "README.md").read_text())
    assert m, "README.md lost its counts marker"
    assert (int(m.group(1)), int(m.group(2))) == (len(specs), len({s.area for s in specs})), \
        "README.md counts are stale: run scripts/update_readme.py"
