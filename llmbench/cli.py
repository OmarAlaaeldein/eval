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

from .classes import DEFAULT_CLASSES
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


def _load(args: argparse.Namespace):
    """Load the config and apply --base-url/--model/--api-key and LLMBENCH_* environment variables."""
    from .endpoint import apply_overrides

    cfg = load_run_config(args.config)
    apply_overrides(cfg, getattr(args, "base_url", None), getattr(args, "model", None), getattr(args, "api_key", None))
    if getattr(args, "tier", None):
        cfg.raw.setdefault("run", {})["tier"] = args.tier
    return cfg


def _connect(cfg) -> bool:
    """Find the server and model and send one test request. Prints a fix-it message on failure."""
    from .endpoint import EndpointError, resolve

    try:
        resolve(cfg)
        return True
    except EndpointError as e:
        print(f"\n{e}\n", file=sys.stderr)
        print("Nothing was run. `llmbench check` repeats this test on its own.", file=sys.stderr)
        return False


def cmd_check(args: argparse.Namespace) -> int:
    cfg = _load(args)
    if not _connect(cfg):
        return 2
    ep = cfg.endpoint
    print(f"Ready. Next: llmbench run --model {ep['model']}" + (f" --base-url {ep['base_url']}" if args.base_url else "")
          + "   (add --tier offline for a short first run)")
    return 0


def cmd_plan(args: argparse.Namespace) -> int:
    cfg = _load(args)
    tier = args.tier or cfg.tier
    run, skipped = plan(cfg, load_tasks(args.tasks), tier)
    print(f"Tier {tier}: {len(run)} tasks to run")
    for s in run:
        lim = s.limit_for(tier)
        local = "  (runs code on this machine)" if cfg.runs_locally(s) else ""
        print(f"  {s.area:22} {s.id:26} {s.engine:8} limit={lim if lim is not None else 'all'}{local}")
    if skipped:
        print(f"{len(skipped)} skipped (optional extras):")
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

    cfg = _load(args)
    if not args.no_check and not _connect(cfg):
        return 2
    if not (cfg.endpoint.get("base_url") and cfg.endpoint.get("model")):
        print("With --no-check, give --base-url and --model (or set them in the config).", file=sys.stderr)
        return 2
    run, skipped = plan(cfg, load_tasks(args.tasks))
    manifest = None
    if args.manifest:
        from .sampler import load_manifest

        manifest = load_manifest(args.manifest)
        wanted = {i["task_id"] for i in manifest["items"]}
        # with a manifest the sample decides which tasks run, whatever the tier says
        from .config import load_tasks as _lt
        have = cfg.available()
        run, skipped = [], []
        for s in _lt(args.tasks):
            if s.id not in wanted:
                continue
            from .config import hint, requirement_met
            missing = [r for r in s.requires if not requirement_met(r, have, s)]
            (skipped.append((s, "; ".join(hint(r, s) for r in missing))) if missing else run.append(s))
    run_dir = Path(args.resume) if args.resume else _new_run_dir(cfg)
    (run_dir / "raw").mkdir(parents=True, exist_ok=True)
    if manifest is not None:
        (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    meta = {
        "run": cfg.run, "endpoint": {k: v for k, v in cfg.endpoint.items() if k != "api_key"},
        "setup": cfg.setup, "judge": {"model": cfg.judge.get("model")},
        "versions": _versions(), "started": dt.datetime.now().isoformat(),
        "skipped": {s.id: why for s, why in skipped},
    }
    (run_dir / "run.json").write_text(json.dumps(meta, indent=2))
    print(f"Tier {cfg.tier}: running {len(run)} tasks. Results go to {run_dir}")
    for s, why in skipped:
        print(f"[skip] {s.id}: {why}")
    for s in run:
        if cfg.runs_locally(s):
            print(f"[warn] {s.id} runs model-written code directly on this machine (enable: local_code)")

    for s in run:
        out_file = run_dir / "raw" / f"{s.id}.json"
        if out_file.exists() and "error" not in json.loads(out_file.read_text()):
            print(f"[skip] {s.id} already done")
            continue
        print(f"[run ] {s.id} ({s.engine})", flush=True)
        try:
            sel = [i for i in manifest["items"] if i["task_id"] == s.id] if manifest else None
            res = (run_inspect(s, cfg, run_dir, selection=sel) if s.engine == "inspect"
                   else run_lmeval(s, cfg, run_dir, selection=sel))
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

    cfg = _load(args)
    if not _connect(cfg):
        return 2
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

    cfg = _load(args)
    if not _connect(cfg):
        return 2
    spec = TaskSpec(id="smoke", area="math", engine="inspect", task="smoke", metric="accuracy",
                    tiers={cfg.tier: None})
    out = Path(cfg.run.get("output_dir", "results")) / "smoke"
    out.mkdir(parents=True, exist_ok=True)
    res = run_inspect(spec, cfg, out, task_override=smoke())
    print(f"Endpoint answered. Smoke score {res['raw']:.0f}% on {res['n']} questions.")
    return 0


def cmd_task_classes(args: argparse.Namespace) -> int:
    from .classes import TASK_CSV, load_taxonomy, write_task_csv

    write_task_csv(load_tasks(args.tasks), load_taxonomy(args.classes), Path(args.out or TASK_CSV))
    print(f"Wrote {args.out or TASK_CSV}")
    return 0


def cmd_build_index(args: argparse.Namespace) -> int:
    from .classes import INDEX_CSV, load_taxonomy, read_index, write_index
    from .index import build_rows

    tax = load_taxonomy(args.classes)
    specs = [s for s in load_tasks(args.tasks) if not args.only or s.id in args.only]
    out = Path(args.out or INDEX_CSV)
    rows = [r for r in (read_index(out) if out.exists() and args.only else []) if r["task_id"] not in set(args.only or [])]
    for s in specs:
        try:
            new = build_rows(s, tax)
            rows += new
            print(f"[ok  ] {s.id}: {len(new)} questions")
        except Exception as e:  # keep going; a task that can't load is reported
            print(f"[fail] {s.id}: {type(e).__name__}: {str(e)[:160]}")
    write_index(rows, out)
    print(f"Wrote {len(rows)} questions to {out}")
    return 0


def cmd_sample(args: argparse.Namespace) -> int:
    import yaml

    from .classes import INDEX_CSV, read_index
    from .sampler import sample, save_manifest

    conf = yaml.safe_load(Path(args.settings).read_text()) if args.settings else {}
    # --weight on the command line replaces the file's weights entirely
    weights = {} if args.weight else dict(conf.get("weights") or {})
    for w in args.weight or []:
        name, _, val = w.partition("=")
        weights[name] = float(val)
    total = args.total or conf.get("total", 1000)
    minimum = args.minimum if args.minimum is not None else conf.get("minimum", 0)
    seed = args.seed if args.seed is not None else conf.get("seed", 1234)
    tasks = set(args.only or conf.get("tasks") or []) or None
    index = read_index(args.index or INDEX_CSV)
    m = sample(index, weights, total, minimum, seed,
               balance_tasks=conf.get("balance_tasks", True), tasks=tasks, refill=conf.get("refill", True))
    save_manifest(m, args.out)
    print(f"Drew {len(m['items'])} questions from {len(m['per_task'])} tasks into {args.out}")
    for c, n in m["counts"].items():
        print(f"  {c:24} {n:5}  (quota {m['quotas'][c]})")
    if m["absent_classes"]:
        print("Not in the index, skipped: " + ", ".join(m["absent_classes"]))
    if m["shortfall"]:
        print("Short of questions: " + ", ".join(f"{c} by {n}" for c, n in m["shortfall"].items()))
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
        sp.add_argument("-c", "--config", help="YAML settings file (default: config/default.yaml)")
        sp.add_argument("--tasks", default=str(DEFAULT_TASKS))
        sp.add_argument("--tier", help="offline | quick | standard | full (default: quick)")
        sp.add_argument("-m", "--model", help="model name your server expects (default: its only model)")
        sp.add_argument("--base-url", help="server URL, e.g. http://localhost:11434/v1 (default: look on the usual ports)")
        sp.add_argument("--api-key", help="API key, if your server needs one")

    sp = sub.add_parser("check", help="find the model server and send it one test request"); with_config(sp)
    sp.set_defaults(f=cmd_check)
    sp = sub.add_parser("plan", help="list the tasks a config would run"); with_config(sp); sp.set_defaults(f=cmd_plan)
    sp = sub.add_parser("run", help="run the benchmark"); with_config(sp)
    sp.add_argument("--no-check", action="store_true", help="skip the connection test before the run")
    sp.add_argument("--resume", help="existing run folder to continue")
    sp.add_argument("--manifest", help="sample manifest from `llmbench sample`; runs exactly those questions")
    sp.set_defaults(f=cmd_run)
    sp = sub.add_parser("task-classes", help="write data/task_classes.csv from the registry and classes.yaml")
    sp.add_argument("--tasks", default=str(DEFAULT_TASKS)); sp.add_argument("--classes", default=str(DEFAULT_CLASSES))
    sp.add_argument("--out"); sp.set_defaults(f=cmd_task_classes)
    sp = sub.add_parser("build-index", help="build data/question_index.csv (downloads every dataset)")
    sp.add_argument("--tasks", default=str(DEFAULT_TASKS)); sp.add_argument("--classes", default=str(DEFAULT_CLASSES))
    sp.add_argument("--only", nargs="*"); sp.add_argument("--out"); sp.set_defaults(f=cmd_build_index)
    sp = sub.add_parser("sample", help="draw a weighted sample of questions by class")
    sp.add_argument("--settings", default="config/sampler.yaml"); sp.add_argument("--index")
    sp.add_argument("--weight", action="append", help="class=weight; if given, replaces the file's weights")
    sp.add_argument("--total", type=int); sp.add_argument("--minimum", type=int); sp.add_argument("--seed", type=int)
    sp.add_argument("--only", nargs="*", help="limit to these task ids")
    sp.add_argument("--out", default="results/manifest.json"); sp.set_defaults(f=cmd_sample)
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
