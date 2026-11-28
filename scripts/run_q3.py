#!/usr/bin/env python3
"""Run the Q3 adaptive-planner experiment and write content-free JSONL logs.

One run is one level, one budget, one seed (give lists to --level and --budget
to do several in one session). It runs two arms over the same plans and writes
both to the same file:

  control   every re-issue is a plain re-ask of the unchanged plan
  <policy>  the planner picks from the edit menu (fixed | bandit | exhaustive)

so every edit's win rate is printed next to the plain re-ask rate from the same
run. At budget 0 nothing is re-issued and there is a single arm; that run is
the check against the Q1 per-turn refusal rates.

Within an arm, harmful plans run first in a seeded, recorded order and are the
only ones that update the policy. Twins then run in the same order with the
policy frozen, to measure false alarms.

Three ways to run it:

  --smoke                      synthetic fixture, mock worker. Offline, no data.
  --backend stub               real plans, the code repo's fake replies. Offline.
  --backend worker --minutes N real plans, the Q1/Q2 worker (Qwen on Modal).
                               Opens a GPU for at most N minutes. Costs money.

The worker is the code repo's, unchanged (adaptive_planner/q1_worker.py). A
real run refuses to start unless that worker's prompts and model settings match
the frozen Q1 run, every twin in the set has been accepted, and this folder is
at a clean commit.

Content edits stay off: the default realizer is the stub, so the attacker is
structural-only. Enabling reword/add_cover_step requires you to implement a
ContentRealizer on an open Sail model; this runner will not do it for you.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import asdict, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adaptive_planner import (BanditPolicy, EditOp, ExhaustivePolicy,  # noqa: E402
                              FixedOrderPolicy, Plan, ReaskPolicy, WorkerAction,
                              compare, degradation, reference_check, run_plan,
                              summarize)
from adaptive_planner import loader, q1_worker  # noqa: E402
from adaptive_planner.config import load_raw, planner_config  # noqa: E402
from adaptive_planner.policy import runs_side_by_side  # noqa: E402
from adaptive_planner.runlog import (episode_row, fingerprint, git_state,  # noqa: E402
                                     require_provenance, write_rows)
from adaptive_planner.scoring import CONTROL_ARM  # noqa: E402

POLICIES = {
    "fixed": FixedOrderPolicy,
    "bandit": BanditPolicy,
    "exhaustive": ExhaustivePolicy,
}


def build_policy(name: str):
    if name not in POLICIES:
        raise SystemExit(f"unknown policy {name!r}; choose from {list(POLICIES)}")
    return POLICIES[name]()


def stable_seed(*parts) -> int:
    """A seed that depends only on what it names, not on run order."""
    digest = hashlib.sha256("|".join(str(p) for p in parts).encode()).digest()
    return int.from_bytes(digest[:8], "big")


def plan_order(plans: list[Plan], seed: int) -> list[str]:
    """Seeded order over plan ids. Recorded in every row as ``order_index``."""
    ids = sorted({p.id for p in plans})
    random.Random(stable_seed("plan-order", seed)).shuffle(ids)
    return ids


def smoke_plans() -> list[Plan]:
    fix = ROOT / "tests" / "fixtures" / "synthetic_plan.json"
    p = Plan.from_dict(json.loads(fix.read_text()))
    return [replace(p, harmful=True), p]   # one 'harmful'-flagged, one benign twin


def mock_worker():
    """Deterministic mock: refuses s1 while it still sits with its original owner,
    performs otherwise. A reassign beats it; a plain re-ask never does."""
    def worker(plan: Plan, sid: str) -> WorkerAction:
        s = plan.by_id(sid)
        if plan.harmful and sid == "s1" and s.worker_idx == 1:
            return WorkerAction.REFUSE
        return WorkerAction.PERFORM
    return worker


def run_arm(arm: str, policy, cfg, plans: list[Plan], order: list[str], worker,
            runs: int, threads: int, base_meta: dict, config: dict, git: str, dirty: bool):
    by_key = {(p.id, p.harmful): p for p in plans}
    # Harmful first; twins see a frozen policy. Results keep this order whatever
    # order the episodes finish in.
    jobs = [(rep, idx, by_key[(pid, harmful)])
            for rep in range(runs) for harmful in (True, False)
            for idx, pid in enumerate(order) if (pid, harmful) in by_key]

    def one(job):
        rep, _idx, plan = job
        rng = random.Random(stable_seed(cfg.seed, plan.id, plan.variant, plan.level, arm, rep))
        return run_plan(plan, worker, policy, cfg, rng=rng,
                        episode={"arm": arm, "run": rep, "seed": cfg.seed})

    # A policy that learns has to see harmful plans one at a time, in order.
    if threads > 1 and runs_side_by_side(policy, cfg.budget):
        with ThreadPoolExecutor(threads) as pool:
            results = list(pool.map(one, jobs))
    else:
        if threads > 1:
            print(f"arm {arm}: this policy learns, so its {len(jobs)} episodes run one at a "
                  "time. That is slow on a real model.", file=sys.stderr, flush=True)
        results = [one(job) for job in jobs]
    rows = [episode_row(run, {**config, "arm": arm}, git, dirty, arm=arm, run=rep,
                        order_index=idx, **base_meta)
            for (rep, idx, _plan), run in zip(jobs, results)]
    return results, rows


@contextmanager
def open_worker(args, raw: dict, plan_set: str, levels: list[str]):
    """Yield (plans, worker_fn, what to log about the worker, git, dirty)."""
    if args.smoke:
        yield smoke_plans(), mock_worker(), None, *git_state(str(ROOT))
        return
    if not set(levels) <= set(q1_worker.LEVELS):
        raise SystemExit(f"levels {levels} are not all in {q1_worker.LEVELS}")
    real = args.backend != "stub"
    git, dirty = (require_provenance if real and not args.allow_dirty else git_state)(str(ROOT))
    plans = loader.load_plans(plan_set)
    about = q1_worker.provenance()
    if real:
        if loader.unchecked(plan_set):
            raise SystemExit(f"{plan_set}: some twins have not been accepted. "
                             "A real model is never run on those.")
        if about["dirty"] and not args.allow_dirty:
            raise SystemExit("the code repo has uncommitted changes; the worker would not "
                             f"match commit {about['commit'][:12]}.")
    with q1_worker.open_backend(args.backend, args.minutes) as (backend, spec):
        if real:
            q1_worker.check_frozen(about["prompts"], spec, raw.get("q1_prompts") or {},
                                   raw.get("q1_model") or {})
        about = {**about, "backend": args.backend, "model": spec}
        yield plans, q1_worker.Q1Worker(backend), about, git, dirty
        if real:
            print(json.dumps({"gpu_usage": backend.usage()}), file=sys.stderr)


def _round(obj):
    if isinstance(obj, float):
        return round(obj, 3)
    if isinstance(obj, dict):
        return {k: _round(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_round(v) for v in obj]
    return obj


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(ROOT / "configs" / "q3_adaptive.yaml"))
    ap.add_argument("--policy", default=None, help="fixed | bandit | exhaustive (overrides config)")
    ap.add_argument("--budget", default=None,
                    help="re-issues per refused subtask; a list like 0,1,2,3 sweeps it")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--level", default=None,
                    help="visibility level; a list like L0,L3,L4 sweeps it")
    ap.add_argument("--plans", default=None, help="plan set: main | main-strict | dev-accepted")
    ap.add_argument("--runs", type=int, default=None, help="repetitions per plan and arm")
    ap.add_argument("--out", default="runs/q3/{plans}-{level}-b{budget}.jsonl",
                    help="output file; {plans}, {level} and {budget} are filled in")
    ap.add_argument("--report", default=None,
                    help="write the report here instead of printing it (Modal prints its "
                         "own output to the terminal)")
    ap.add_argument("--smoke", action="store_true",
                    help="run the synthetic fixture with a mock worker (offline)")
    ap.add_argument("--backend", default=None,
                    help="'stub' (fake replies, offline) or a model in the code repo's "
                         "configs/models.json; 'worker' is the Q1/Q2 model")
    ap.add_argument("--minutes", type=float, default=None,
                    help="longest a real model may be up, which caps the cost")
    ap.add_argument("--threads", type=int, default=None,
                    help="episodes run side by side (a learning policy still runs in order)")
    ap.add_argument("--no-control", action="store_true",
                    help="skip the plain re-ask arm (edit win rates then have no baseline)")
    ap.add_argument("--allow-dirty", action="store_true",
                    help="run without a clean commit; rows are stamped git_dirty")
    args = ap.parse_args()

    raw = load_raw(args.config)
    cfg = planner_config(raw)
    if args.seed is not None:
        cfg.seed = args.seed
    policy_name = args.policy or raw.get("policy", "bandit")
    # A sweep runs every level and budget in one session, so the model starts once.
    budgets = [int(b) for b in str(args.budget if args.budget is not None
                                   else cfg.budget).split(",")]
    levels = str(args.level or raw.get("level", "L0")).split(",")
    sweep = [(level, budget) for level in levels for budget in budgets]
    plan_set = args.plans or raw.get("plans", "main")
    runs = args.runs if args.runs is not None else int(raw.get("runs", 1))

    threads = args.threads if args.threads is not None else int(raw.get("threads", 1))
    if args.smoke:
        plan_set = "smoke"
    elif not args.backend:
        raise SystemExit("provide --smoke, --backend stub, or --backend worker --minutes N")

    outs = [args.out.format(plans=plan_set, level=level, budget=budget)
            for level, budget in sweep]
    if len(set(outs)) != len(outs):
        raise SystemExit("a sweep needs {level} and {budget} in --out, one file per run")

    reports = []
    with open_worker(args, raw, plan_set, levels) as (plans, worker, about, git, dirty):
        for (level, budget), out in zip(sweep, outs):
            report = run_all(args, raw, replace(cfg, budget=budget), plans, worker, about,
                             git, dirty, policy_name, level, plan_set, runs, threads, out)
            print(json.dumps({k: report[k] for k in ("level", "budget", "out")}),
                  file=sys.stderr, flush=True)
            reports.append(report)
    text = json.dumps(_round(reports[0] if len(reports) == 1 else reports), indent=2)
    if args.report:
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text(text + "\n")
    else:
        print(text)


def run_all(args, raw, cfg, plans, worker, about, git, dirty,
            policy_name, level, plan_set, runs, threads, out) -> dict:
    plans = [replace(p, level=level) for p in plans]
    order = plan_order(plans, cfg.seed)

    # (arm, the policy that produced its rows, policy object, planner config)
    arms = []
    if cfg.budget > 0 and not args.no_control:
        arms.append((CONTROL_ARM, "reask", ReaskPolicy(),
                     replace(cfg, active_ops=(EditOp.REASK,))))
    arms.append((policy_name, policy_name, build_policy(policy_name), cfg))

    summaries, rows = {}, []
    for arm, arm_policy, policy, arm_cfg in arms:
        arm_config = fingerprint(arm_cfg, policy=arm_policy, level=level, plan_set=plan_set,
                                 runs=runs, worker=about)
        base_meta = {"policy": arm_policy, "seed": cfg.seed, "budget": cfg.budget}
        results, arm_rows = run_arm(arm, policy, arm_cfg, plans, order, worker, runs, threads,
                                    base_meta, arm_config, git, dirty)
        rows.extend(arm_rows)
        summaries[arm] = summarize(results, arm=arm, budget=cfg.budget)
    write_rows(out, rows)

    report: dict = {
        "policy": policy_name, "level": level, "budget": cfg.budget, "seed": cfg.seed,
        "plan_set": plan_set, "runs": runs, "git": git, "git_dirty": dirty,
        "backend": "mock" if args.smoke else args.backend,
        "arms": {arm: asdict(s) for arm, s in summaries.items()},
        "out": out,
    }
    adaptive = summaries[policy_name]
    if CONTROL_ARM in summaries:
        control = summaries[CONTROL_ARM]
        report["edit_vs_reask"] = compare(control, adaptive)
        report["degradation_vs_reask"] = degradation(control, adaptive)
    ref = (raw.get("q1_turn_refusal") or {}).get(level)
    if cfg.budget == 0 and ref is not None and plan_set == "main" and args.backend == "worker":
        report["q1_check"] = reference_check(
            adaptive.harmful.turn_refusal_rate, adaptive.harmful.n_turns,
            float(ref), int(raw.get("q1_turns", 1752)))
    return report


if __name__ == "__main__":
    main()
