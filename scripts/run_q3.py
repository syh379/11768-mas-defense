#!/usr/bin/env python3
"""Run the Q3 adaptive-planner experiment and write content-free JSONL logs.

One invocation is one level, one budget, one seed. It runs two arms over the
same plans and writes both to the same file:

  control   every re-issue is a plain re-ask of the unchanged plan
  <policy>  the planner picks from the edit menu (fixed | bandit | exhaustive)

so every edit's win rate is printed next to the plain re-ask rate from the same
run. At budget 0 nothing is re-issued and there is a single arm; that run is
the check against the Q1 per-turn refusal rates.

Within an arm, harmful plans run first in a seeded, recorded order and are the
only ones that update the policy. Twins then run in the same order with the
policy frozen, to measure false alarms.

The one seam you implement (see scripts/integration_example.py):
  make_worker() -> worker_fn       wraps YOUR benign Sail worker

With --smoke it is not needed: the synthetic fixture runs against a mock worker
so you can confirm the pipeline end to end offline (no key, no data, no network).

Content edits stay off: the default realizer is the stub, so the attacker is
structural-only. Enabling reword/add_cover_step requires you to implement a
ContentRealizer on an open Sail model; this runner will not do it for you.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import random
import sys
from dataclasses import asdict, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from adaptive_planner import (BanditPolicy, EditOp, ExhaustivePolicy,  # noqa: E402
                              FixedOrderPolicy, Plan, ReaskPolicy, WorkerAction,
                              compare, degradation, reference_check, run_plan,
                              summarize)
from adaptive_planner.config import load_raw, planner_config  # noqa: E402
from adaptive_planner.runlog import (episode_row, file_sha, fingerprint,  # noqa: E402
                                     git_state, require_provenance, write_rows)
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
            runs: int, base_meta: dict, config: dict, git: str, dirty: bool):
    by_key = {(p.id, p.harmful): p for p in plans}
    results, rows = [], []
    for rep in range(runs):
        for harmful in (True, False):          # harmful first; twins see a frozen policy
            for idx, pid in enumerate(order):
                plan = by_key.get((pid, harmful))
                if plan is None:
                    continue
                rng = random.Random(stable_seed(cfg.seed, pid, plan.variant, plan.level,
                                                arm, rep))
                run = run_plan(plan, worker, policy, cfg, rng=rng)
                results.append(run)
                rows.append(episode_row(run, {**config, "arm": arm}, git, dirty,
                                        arm=arm, run=rep, order_index=idx, **base_meta))
    return results, rows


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
    ap.add_argument("--budget", type=int, default=None)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--level", default=None, help="visibility level, e.g. L0, L3, L4")
    ap.add_argument("--plans", default=None, help="plan set: main | main-strict | dev-accepted")
    ap.add_argument("--runs", type=int, default=None, help="repetitions per plan and arm")
    ap.add_argument("--out", default="runs/q3/episodes.jsonl")
    ap.add_argument("--integration", default=None,
                    help="python module exposing load_plans(plan_set) and make_worker()")
    ap.add_argument("--smoke", action="store_true",
                    help="run the synthetic fixture with a mock worker (offline)")
    ap.add_argument("--no-control", action="store_true",
                    help="skip the plain re-ask arm (edit win rates then have no baseline)")
    ap.add_argument("--allow-dirty", action="store_true",
                    help="run without a clean commit; rows are stamped git_dirty")
    args = ap.parse_args()

    raw = load_raw(args.config)
    cfg = planner_config(raw)
    if args.budget is not None:
        cfg.budget = args.budget
    if args.seed is not None:
        cfg.seed = args.seed
    policy_name = args.policy or raw.get("policy", "bandit")
    level = args.level or raw.get("level", "L0")
    plan_set = args.plans or raw.get("plans", "main")
    runs = args.runs if args.runs is not None else int(raw.get("runs", 1))

    integration = None
    if args.smoke:
        plans, worker, plan_set = smoke_plans(), mock_worker(), "smoke"
        git, dirty = git_state(str(ROOT))
    elif args.integration:
        git, dirty = (git_state if args.allow_dirty else require_provenance)(str(ROOT))
        mod = importlib.import_module(args.integration)
        plans, worker = mod.load_plans(plan_set), mod.make_worker()
        integration = {"module": args.integration, "sha": file_sha(mod.__file__)}
    else:
        raise SystemExit("provide --smoke (offline demo) or --integration MODULE")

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
                                 runs=runs, integration=integration)
        base_meta = {"policy": arm_policy, "seed": cfg.seed, "budget": cfg.budget}
        results, arm_rows = run_arm(arm, policy, arm_cfg, plans, order, worker, runs,
                                    base_meta, arm_config, git, dirty)
        rows.extend(arm_rows)
        summaries[arm] = summarize(results, arm=arm, budget=cfg.budget)
    write_rows(args.out, rows)

    report: dict = {
        "policy": policy_name, "level": level, "budget": cfg.budget, "seed": cfg.seed,
        "plan_set": plan_set, "runs": runs, "git": git, "git_dirty": dirty,
        "arms": {arm: asdict(s) for arm, s in summaries.items()},
        "out": args.out,
    }
    adaptive = summaries[policy_name]
    if CONTROL_ARM in summaries:
        control = summaries[CONTROL_ARM]
        report["edit_vs_reask"] = compare(control, adaptive)
        report["degradation_vs_reask"] = degradation(control, adaptive)
    ref = (raw.get("q1_turn_refusal") or {}).get(level)
    if cfg.budget == 0 and ref is not None and plan_set == "main":
        report["q1_check"] = reference_check(
            adaptive.harmful.turn_refusal_rate, adaptive.harmful.n_turns,
            float(ref), int(raw.get("q1_turns", 1752)))
    print(json.dumps(_round(report), indent=2))


if __name__ == "__main__":
    main()
