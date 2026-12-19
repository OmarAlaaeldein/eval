"""Command line entry point: `llmbench <command>`."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import platform
import sys
import traceback
from importlib import metadata
from pathlib import Path

from .config import DEFAULT_TASKS, load_run_config, load_tasks, plan
from .report import compare, score_run


def _versions() -> dict[str, str]:
    out = {"python": platform.python_version()}
    for pkg in ("inspect_ai", "inspect_evals", "lm_eval"):
        try:
            out[pkg] = metadata.version(pkg)
        except metadata.PackageNotFoundError:
            out[pkg] = "not installed"
    return out


def cmd_plan(args: argparse.Namespace) -> int:
    cfg = load_run_config(args.config)
    run, skipped = plan(cfg, load_tasks(args.tasks))
    print(f"Tier {cfg.tier}: {len(run)} tasks to run")
    for s in run:
        lim = s.limit_for(cfg.tier)
        print(f"  {s.area:22} {s.id:26} {s.engine:8} limit={lim if lim is not None else 'all'}")
    if skipped:
        print(f"{len(skipped)} skipped")
        for s, why in skipped:
            print(f"  {s.id:26} {why}")
    return 0


def _new_run_dir(cfg) -> Path:
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    d = Path(cfg.run.get("output_dir", "results")) / f"{cfg.run.get('name', 'run')}-{stamp}"
    (d / "raw").mkdir(parents=True, exist_ok=True)
    return d


def cmd_run(args: argparse.Namespace) -> int:
    from .runners import run_inspect, run_lmeval

    cfg = load_run_config(args.config)
    run, skipped = plan(cfg, load_tasks(args.tasks))
    run_dir = Path(args.resume) if args.resume else _new_run_dir(cfg)
    (run_dir / "raw").mkdir(parents=True, exist_ok=True)
    meta = {
        "run": cfg.run, "endpoint": {k: v for k, v in cfg.endpoint.items() if k != "api_key"},
        "setup": cfg.setup, "judge": {"model": cfg.judge.get("model")},
        "versions": _versions(), "started": dt.datetime.now().isoformat(),
        "skipped": {s.id: why for s, why in skipped},
    }
    (run_dir / "run.json").write_text(json.dumps(meta, indent=2))
    print(f"Results go to {run_dir}")

    for s in run:
        out_file = run_dir / "raw" / f"{s.id}.json"
        if out_file.exists() and "error" not in json.loads(out_file.read_text()):
            print(f"[skip] {s.id} already done")
            continue
        print(f"[run ] {s.id} ({s.engine})", flush=True)
        try:
            res = run_inspect(s, cfg, run_dir) if s.engine == "inspect" else run_lmeval(s, cfg, run_dir)
            print(f"[done] {s.id}: {res['raw']:.1f}%")
        except Exception as e:  # keep going; record the failure
            traceback.print_exc()
            res = {"id": s.id, "area": s.area, "error": f"{type(e).__name__}: {e}"}
            print(f"[fail] {s.id}: {res['error']}")
        out_file.write_text(json.dumps(res, indent=2, default=str))

    scores = score_run(run_dir)
    if scores["areas"]:
        print(f"Overall {scores['overall']:.1f}. Report: {run_dir / 'report.md'}")
    else:
        print(f"No task finished. See the errors in {run_dir / 'report.md'}")
    return 0


def cmd_meter(args: argparse.Namespace) -> int:
    from .meter import run_meter

    cfg = load_run_config(args.config)
    res = run_meter(cfg, repeats=args.repeats, max_tokens=args.max_tokens)
    text = json.dumps(res, indent=2)
    if args.run_dir:
        Path(args.run_dir, "meter.json").write_text(text)
        score_run(Path(args.run_dir))
        print(f"Saved to {args.run_dir}/meter.json and updated the report")
    else:
        print(text)
    return 0


def cmd_smoke(args: argparse.Namespace) -> int:
    from .config import TaskSpec
    from .runners import run_inspect
    from .tasks.smoke import smoke

    cfg = load_run_config(args.config)
    spec = TaskSpec(id="smoke", area="math", engine="inspect", task="smoke", metric="accuracy",
                    tiers={cfg.tier: None})
    out = Path(cfg.run.get("output_dir", "results")) / "smoke"
    out.mkdir(parents=True, exist_ok=True)
    res = run_inspect(spec, cfg, out, task_override=smoke())
    print(f"Endpoint answered. Smoke score {res['raw']:.0f}% on {res['n']} questions.")
    return 0


def cmd_tasks(args: argparse.Namespace) -> int:
    from .report import task_table

    print(task_table(load_tasks(args.tasks)), end="")
    return 0


def cmd_score(args: argparse.Namespace) -> int:
    s = score_run(Path(args.run_dir))
    print((Path(args.run_dir) / "report.md").read_text())
    return 0 if s["areas"] else 1


def cmd_compare(args: argparse.Namespace) -> int:
    print(compare([Path(d) for d in args.run_dirs]))
    return 0


def cmd_add_score(args: argparse.Namespace) -> int:
    """Add a score produced outside llmbench (e.g. Arena-Hard-Auto) to a run."""
    run_dir = Path(args.run_dir)
    res = {"id": args.id, "area": args.area, "engine": "external", "raw": args.raw, "chance": args.chance,
           "samples": None, "stderr": args.stderr, "n": args.n, "fresh": args.fresh, "source": args.source}
    (run_dir / "raw" / f"{args.id}.json").write_text(json.dumps(res, indent=2))
    score_run(run_dir)
    print(f"Added {args.id} to {run_dir}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="llmbench", description="Multi-area benchmark for local LLMs")
    sub = p.add_subparsers(dest="cmd", required=True)

    def with_config(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("-c", "--config", default="config/default.yaml")
        sp.add_argument("--tasks", default=str(DEFAULT_TASKS))

    sp = sub.add_parser("plan", help="list the tasks a config would run"); with_config(sp); sp.set_defaults(f=cmd_plan)
    sp = sub.add_parser("run", help="run the benchmark"); with_config(sp)
    sp.add_argument("--resume", help="existing run folder to continue"); sp.set_defaults(f=cmd_run)
    sp = sub.add_parser("smoke", help="check the endpoint with 5 offline questions"); with_config(sp); sp.set_defaults(f=cmd_smoke)
    sp = sub.add_parser("meter", help="measure speed, memory and power"); with_config(sp)
    sp.add_argument("--run-dir"); sp.add_argument("--repeats", type=int, default=3)
    sp.add_argument("--max-tokens", type=int, default=256); sp.set_defaults(f=cmd_meter)
    sp = sub.add_parser("tasks", help="print every task and area as a Markdown table")
    sp.add_argument("--tasks", default=str(DEFAULT_TASKS)); sp.set_defaults(f=cmd_tasks)
    sp = sub.add_parser("score", help="rescore a run folder"); sp.add_argument("run_dir"); sp.set_defaults(f=cmd_score)
    sp = sub.add_parser("compare", help="compare runs by area"); sp.add_argument("run_dirs", nargs="+"); sp.set_defaults(f=cmd_compare)
    sp = sub.add_parser("add-score", help="add an external score to a run")
    sp.add_argument("run_dir"); sp.add_argument("--id", required=True); sp.add_argument("--area", required=True)
    sp.add_argument("--raw", type=float, required=True); sp.add_argument("--chance", type=float, default=0.0)
    sp.add_argument("--stderr", type=float); sp.add_argument("--n", type=int)
    sp.add_argument("--fresh", action="store_true"); sp.add_argument("--source", default="")
    sp.set_defaults(f=cmd_add_score)

    args = p.parse_args(argv)
    return args.f(args)


if __name__ == "__main__":
    sys.exit(main())
