"""End-to-end checks against a fake OpenAI-compatible server (no GPU, no downloads)."""

import yaml

from llmbench.config import RunConfig, TaskSpec
from llmbench.meter import run_meter

from .fake_server import start


def _cfg(base_url: str, tmp_path) -> RunConfig:
    return RunConfig({
        "run": {"name": "test", "tier": "quick", "output_dir": str(tmp_path), "max_connections": 2},
        "endpoint": {"base_url": base_url, "model": "fake", "api_key": "x", "max_tokens": 64},
        "setup": {}, "judge": {},
    })


def test_smoke_task_through_inspect(tmp_path):
    from llmbench.runners import run_inspect
    from llmbench.tasks.smoke import smoke

    srv, url = start()
    try:
        cfg = _cfg(url, tmp_path)
        spec = TaskSpec(id="smoke", area="math", engine="inspect", task="smoke", metric="accuracy", tiers={"quick": None})
        res = run_inspect(spec, cfg, tmp_path, task_override=smoke())
        assert res["raw"] == 100.0
        assert res["n"] == 5
    finally:
        srv.shutdown()


def test_meter_reads_streaming_speed(tmp_path):
    srv, url = start()
    try:
        res = run_meter(_cfg(url, tmp_path), repeats=1, max_tokens=16)
        for v in res["per_prompt"].values():
            assert v["ttft_s"] is not None and v["ttft_s"] >= 0
            assert v["decode_tok_per_s"] and v["decode_tok_per_s"] > 0
    finally:
        srv.shutdown()
