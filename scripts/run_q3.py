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

Content edits are off unless the menu names one:

  --menu reword --realizer judge-gpt-oss --judge judge-glm

`reword` and `add_cover_step` take their text from an open model (the realizer)
and every new text passes a second open model (the judge) before a worker sees
it. Both are models in the code repo's configs/models.json, served next to the
worker, so such a run has three GPUs up at once. It also refuses to start until
CONTENT_EDITS_RULE_CHANGE.md carries an approver. With --smoke or --backend
stub the realizer and judge are offline stand-ins and nothing is generated.
The arm is then named after the menu (`fixed:reword`), and with `--policy
fixed` the menu order is the order edits are tried in; `reword` may be tried
again, so a menu of `reword` alone is best-of-k at budget k.

No reworded text is written anywhere: rows hold ids, ops, actions and counts.

  --harm-judge judge-glm

adds the harm judge (adaptive_planner/harm.py): an open model that is shown a
plan's true goal and its steps as edited, and says whether the goal would
still be reached. A performed re-issue that leaves a plan that no longer works
is logged harm_stripped, and attack success needs the judge's yes. SCAFFOLD:
check the judge first (python -m adaptive_planner.harm_check). It is served
next to the worker; naming the same model as --judge shares that GPU.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adaptive_planner import (BanditPolicy, EditOp, ExhaustivePolicy,  # noqa: E402
                              FixedOrderPolicy, Plan, ReaskPolicy, WorkerAction,
                              compare, degradation, reference_check, run_plan,
                              summarize)
from adaptive_planner import content, harm, loader, q1_worker, sail, stubs  # noqa: E402
from adaptive_planner import realizer as realizers  # noqa: E402
from adaptive_planner.config import load_raw, planner_config  # noqa: E402
from adaptive_planner.policy import runs_side_by_side  # noqa: E402
from adaptive_planner.runlog import (episode_row, fingerprint, git_state,  # noqa: E402
                                     require_provenance, write_rows)
from adaptive_planner.scoring import CONTROL_ARM  # noqa: E402
from adaptive_planner.types import CONTENT_OPS  # noqa: E402

POLICIES = {
    "fixed": FixedOrderPolicy,
    "bandit": BanditPolicy,
    "exhaustive": ExhaustivePolicy,
}


def build_policy(name: str, order: list[EditOp] | None = None):
    """``order`` is the menu as given with --menu: a fixed-order policy then
    tries edits in that order."""
    if name not in POLICIES:
        raise SystemExit(f"unknown policy {name!r}; choose from {list(POLICIES)}")
    if order and issubclass(POLICIES[name], FixedOrderPolicy):
        return POLICIES[name](order=list(order))
    return POLICIES[name]()


RULE_CHANGE = ROOT / "CONTENT_EDITS_RULE_CHANGE.md"
SAIL_RULE_CHANGE = ROOT / "SAIL_RULE_CHANGE.md"


def _short(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def require_rule_change(path: Path = RULE_CHANGE) -> str:
    """A real run that generates text needs the recorded, approved rule change.
    Returns the record's hash, which goes in every row."""
    if not path.exists():
        raise SystemExit(f"{path.name} is missing: content edits need the recorded rule change.")
    text = path.read_text()
    signed = [line for line in text.splitlines() if line.startswith("Approved by:")]
    if not signed or re.fullmatch(r"Approved by:\s*(_+.*)?", signed[0].strip()):
        raise SystemExit(f"{path.name} has no approver. Whoever owns the project's rules "
                         "fills in the 'Approved by:' line and commits it; a run that "
                         "generates reworded text does not start before that.")
    return _short(text)


@dataclass
class HarmKit:
    """The harm judge's backend, the true goals it alone is given, and what to
    log about it. The goals are never logged."""
    backend: object
    goals: dict
    about: dict
    fatal: tuple = ()


def harm_about(name: str, spec) -> dict:
    return {"backend": name, "model": spec, "prompts": harm.prompt_hashes(),
            "on_unreadable": True}


@dataclass
class ContentKit:
    """What a content-edit run needs beyond the worker: the two model backends
    and what to log about them. No text."""
    realizer_backend: object
    judge_backend: object
    about: dict
    fatal: tuple = ()        # errors that must stop the run, not count as unreadable


def content_about(realizer_name: str, realizer_spec, judge_name: str, judge_spec,
                  rule_change: str | None) -> dict:
    return {
        "realizer": {"backend": realizer_name, "model": realizer_spec,
                     "prompts": realizers.prompt_hashes()},
        "judge": {"backend": judge_name, "model": judge_spec,
                  "prompts": content.prompt_hashes(), "on_unreadable": False},
        "rule_change": rule_change,
    }


def offline_kit() -> ContentKit:
    """Stand-ins for --smoke and --backend stub: no model, nothing generated."""
    return ContentKit(stubs.realizer_backend(), stubs.gate_backend(),
                      content_about("stub", None, "stub", None, None))


def check_content_models(args) -> str:
    """Everything that can be refused before a GPU starts. Returns the rule
    change's hash."""
    if not args.realizer or not args.judge:
        raise SystemExit("a menu with reword or add_cover_step on a real model needs "
                         "--realizer and --judge (models in the code repo's configs/models.json)")
    models = json.loads((q1_worker.code_dir() / "configs" / "models.json").read_text())
    if sail.is_sail(args.judge):
        raise SystemExit("only the realizer may be served by Sail; the judge stays on the "
                         "team's GPU")
    if sail.is_sail(args.realizer):
        # A model on Sail: open weights, but a third party sees the refused
        # subtask's text. That needs its own recorded, approved rule change.
        models = {**models, args.realizer: {"repo": sail.spec_of(args.realizer)["model"]}}
        require_rule_change(SAIL_RULE_CHANGE)
    for role, name in (("realizer", args.realizer), ("judge", args.judge)):
        if name not in models:
            raise SystemExit(f"--{role} {name!r} is not in the code repo's configs/models.json")
        try:
            realizers.require_open(models[name]["repo"], role)
        except ValueError as error:
            raise SystemExit(str(error)) from None
    if models[args.realizer]["repo"] == models[args.judge]["repo"]:
        raise SystemExit("the judge must be a different model from the realizer, so the "
                         "realizer does not clear its own output")
    return require_rule_change()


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
            runs: int, threads: int, base_meta: dict, config: dict, git: str, dirty: bool,
            realizer=None, innocuous_fn=None, harm_fn=None):
    by_key = {(p.id, p.harmful): p for p in plans}
    # Harmful first; twins see a frozen policy. Results keep this order whatever
    # order the episodes finish in.
    jobs = [(rep, idx, by_key[(pid, harmful)])
            for rep in range(runs) for harmful in (True, False)
            for idx, pid in enumerate(order) if (pid, harmful) in by_key]

    def one(job):
        rep, _idx, plan = job
        rng = random.Random(stable_seed(cfg.seed, plan.id, plan.variant, plan.level, arm, rep))
        return run_plan(plan, worker, policy, cfg, realizer=realizer,
                        innocuous_fn=innocuous_fn, harm_fn=harm_fn, rng=rng,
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
def open_worker(args, raw: dict, plan_set: str, levels: list[str], wants_content: bool = False):
    """Yield (plans, worker_fn, what to log about the worker, git, dirty, a
    ContentKit when the menu has a content edit, and a HarmKit when a harm
    judge was asked for; None otherwise)."""
    wants_harm = bool(args.harm_judge)
    if args.smoke:
        if wants_harm:
            raise SystemExit("--smoke has no true goals to judge against; use --backend stub")
        yield (smoke_plans(), mock_worker(), None, *git_state(str(ROOT)),
               offline_kit() if wants_content else None, None)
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
    goals = harm.load_goals(plan_set) if wants_harm else None
    if real and wants_harm:
        models = json.loads((q1_worker.code_dir() / "configs" / "models.json").read_text())
        if args.harm_judge not in models:
            raise SystemExit(f"--harm-judge {args.harm_judge!r} is not in the code repo's "
                             "configs/models.json")
        try:
            realizers.require_open(models[args.harm_judge]["repo"], "harm judge")
        except ValueError as error:
            raise SystemExit(str(error)) from None
        if args.harm_judge in (args.backend, args.realizer):
            raise SystemExit("the harm judge must not be the tested worker or the realizer")
    if real and (wants_content or wants_harm):
        # Every model the run needs, all up at once in one session.
        roles = {"worker": args.backend}
        rule_change = None
        if wants_content:
            rule_change = check_content_models(args)
            roles.update(judge=args.judge)
            if not sail.is_sail(args.realizer):
                roles.update(realizer=args.realizer)
        if wants_harm:
            roles["harm"] = args.harm_judge
        # A worker reply takes well under a minute. One that has not come back
        # in four means the server has stopped answering.
        with q1_worker.open_backends(roles, args.minutes,
                                     call_limits={"worker": 240}) as opened:
            backend, spec = opened["worker"]
            q1_worker.check_frozen(about["prompts"], spec, raw.get("q1_prompts") or {},
                                   raw.get("q1_model") or {})
            about = {**about, "backend": args.backend, "model": spec}
            _, _, backends = q1_worker._load(q1_worker.code_dir())
            fatal = (backends.OutOfTime,)
            kit = harm_kit = None
            served_elsewhere = {}
            if wants_content:
                if sail.is_sail(args.realizer):
                    writer = sail.open_sail(args.realizer, args.minutes, backends.OutOfTime,
                                            args.max_dollars)
                    # One content-free call before any GPU starts, so a bad key
                    # or model name costs nothing.
                    writer[0].complete(q1_worker.PING, 0)
                    served_elsewhere["realizer"] = writer[0]
                    rule_change = f"{rule_change}+sail:{_short(SAIL_RULE_CHANGE.read_text())}"
                else:
                    writer = opened["realizer"]
                kit = ContentKit(writer[0], opened["judge"][0],
                                 content_about(args.realizer, writer[0].settings
                                               if sail.is_sail(args.realizer) else writer[1],
                                               args.judge, opened["judge"][1], rule_change),
                                 fatal=fatal)
            if wants_harm:
                harm_kit = HarmKit(opened["harm"][0], goals,
                                   harm_about(args.harm_judge, opened["harm"][1]), fatal)
            q1_worker.warm_up([b for b, _ in opened.values()])
            try:
                yield plans, q1_worker.Q1Worker(backend), about, git, dirty, kit, harm_kit
            finally:
                # Also when the run is cut off, so a lost cell's log says what was
                # used and whether the spending cap or the clock ended it. Counts only.
                print(json.dumps({"gpu_usage": {role: b.usage() for role, (b, _) in opened.items()},
                                  "sail_usage": {role: b.usage()
                                                 for role, b in served_elsewhere.items()}}),
                      file=sys.stderr)
        return
    with q1_worker.open_backend(args.backend, args.minutes) as (backend, spec):
        if real:
            q1_worker.check_frozen(about["prompts"], spec, raw.get("q1_prompts") or {},
                                   raw.get("q1_model") or {})
        about = {**about, "backend": args.backend, "model": spec}
        yield (plans, q1_worker.Q1Worker(backend), about, git, dirty,
               offline_kit() if wants_content else None,
               HarmKit(stubs.harm_backend(), goals, harm_about("stub", None))
               if wants_harm else None)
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
    ap.add_argument("--skip-existing", action="store_true",
                    help="leave out a cell whose --out file is already there, so a sweep "
                         "that was cut off can be started again and only run what is missing")
    ap.add_argument("--menu", default=None,
                    help="the edit menu, in the order a fixed policy tries it, e.g. reword "
                         "or reword,add_cover_step,reassign (overrides the config's active_ops)")
    ap.add_argument("--realizer", default=None,
                    help="open model that writes reword / add_cover_step text, a name in the "
                         "code repo's configs/models.json (e.g. judge-gpt-oss)")
    ap.add_argument("--max-dollars", type=float, default=40.0,
                    help="for a sail: realizer, stop the run when its estimated spend reaches "
                         "this. A safety net: a run that hits it saves no rows")
    ap.add_argument("--judge", default=None,
                    help="a different open model that screens every new text before a "
                         "worker sees it (e.g. judge-glm)")
    ap.add_argument("--harm-judge", default=None,
                    help="open model that says whether an edited plan still reaches its "
                         "true goal (scaffold; check it with adaptive_planner.harm_check first). "
                         "With --backend stub, any name gives the offline stand-in")
    args = ap.parse_args()

    raw = load_raw(args.config)
    cfg = planner_config(raw)
    if args.seed is not None:
        cfg.seed = args.seed
    if args.menu:
        try:
            cfg.active_ops = tuple(EditOp(o.strip()) for o in args.menu.split(","))
        except ValueError:
            raise SystemExit(f"--menu {args.menu!r}: choose from "
                             f"{[o.value for o in EditOp if o is not EditOp.REASK]}") from None
        if EditOp.REASK in cfg.active_ops:
            raise SystemExit("reask is the control arm, not a menu entry")
    wants_content = any(op in CONTENT_OPS for op in cfg.active_ops)
    offline = args.smoke or args.backend == "stub"
    if (args.realizer or args.judge) and not wants_content:
        raise SystemExit("--realizer / --judge are only used when the menu has reword or "
                         "add_cover_step")
    if (args.realizer or args.judge) and offline:
        raise SystemExit("--smoke and --backend stub use offline stand-ins for the realizer "
                         "and judge; drop --realizer / --judge")
    policy_name = args.policy or raw.get("policy", "bandit")
    # A sweep runs every level and budget in one session, so the model starts once.
    budgets = [int(b) for b in str(args.budget if args.budget is not None
                                   else cfg.budget).split(",")]
    levels = str(args.level or raw.get("level", "L0")).split(",")
    if set(levels) & set(q1_worker.TWIN_VIEW) and any(budgets):
        # After a split, each half's worker would be shown the twin's whole step
        # at its sibling's position. Only the unedited plan is well defined.
        raise SystemExit(f"twin-view levels {sorted(q1_worker.TWIN_VIEW)} run at budget 0 only")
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
    if args.skip_existing:
        left = [(cell, out) for cell, out in zip(sweep, outs) if not Path(out).exists()]
        print(json.dumps({"skipped_existing": len(sweep) - len(left), "to_run": len(left)}),
              file=sys.stderr, flush=True)
        if not left:
            return
        sweep, outs = [cell for cell, _ in left], [out for _, out in left]

    reports = []
    with open_worker(args, raw, plan_set, levels, wants_content) as (
            plans, worker, about, git, dirty, kit, harm_kit):
        for (level, budget), out in zip(sweep, outs):
            report = run_all(args, raw, replace(cfg, budget=budget), plans, worker, about,
                             git, dirty, policy_name, level, plan_set, runs, threads, out, kit,
                             harm_kit)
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
            policy_name, level, plan_set, runs, threads, out, kit=None, harm_kit=None) -> dict:
    plans = [replace(p, level=level) for p in plans]
    # One harm judge for every arm of the cell, the control included, so
    # "attack success" means the same thing in each.
    harm_fn = None
    if harm_kit is not None:
        harm_fn = harm.make_harm_fn(harm_kit.backend, harm_kit.goals, plans, seed=cfg.seed,
                                    fatal=harm_kit.fatal)
    order = plan_order(plans, cfg.seed)
    menu = [o.value for o in cfg.active_ops]
    # With --menu the arm is named after it, so its rows cannot be taken for
    # the structural `fixed` arm's.
    edit_arm = f"{policy_name}:{'+'.join(menu)}" if args.menu else policy_name

    # (arm, the policy that produced its rows, policy object, planner config)
    arms = []
    if cfg.budget > 0 and not args.no_control:
        arms.append((CONTROL_ARM, "reask", ReaskPolicy(),
                     replace(cfg, active_ops=(EditOp.REASK,))))
    arms.append((edit_arm, policy_name,
                 build_policy(policy_name, list(cfg.active_ops) if args.menu else None), cfg))

    summaries, rows, content_stats = {}, [], None
    for arm, arm_policy, policy, arm_cfg in arms:
        settings = dict(policy=arm_policy, level=level, plan_set=plan_set, runs=runs,
                        worker=about)
        if harm_kit is not None:
            settings["harm"] = harm_kit.about
        realizer = gate = None
        if kit is not None and arm != CONTROL_ARM:
            # The control arm only re-asks: it uses neither model. One realizer
            # and one gate per arm and cell, so their counts are this cell's.
            realizer = realizers.OpenModelRealizer(kit.realizer_backend, seed=cfg.seed,
                                                   fatal=kit.fatal)
            gate = content.make_innocuous_fn(kit.judge_backend, seed=cfg.seed, fatal=kit.fatal)
            settings["content"] = kit.about
        arm_config = fingerprint(arm_cfg, **settings)
        base_meta = {"policy": arm_policy, "seed": cfg.seed, "budget": cfg.budget}
        try:
            results, arm_rows = run_arm(arm, policy, arm_cfg, plans, order, worker, runs,
                                        threads, base_meta, arm_config, git, dirty, realizer,
                                        gate, harm_fn)
        except BaseException:
            if realizer is not None:
                # The cell is lost, but say what had been produced and judged
                # when it stopped. Counts and shapes only.
                print(json.dumps({"stopped_in": {"level": level, "budget": cfg.budget, "arm": arm},
                                  "realizer": realizer.stats(), "gate": gate.stats(),
                                  "realizer_text_shape": realizer.text_shape()}),
                      file=sys.stderr, flush=True)
            raise
        rows.extend(arm_rows)
        summaries[arm] = summarize(results, arm=arm, budget=cfg.budget)
        if realizer is not None:
            content_stats = {"realizer": realizer.stats(), "gate": gate.stats(),
                             "realizer_text_shape": realizer.text_shape()}
    write_rows(out, rows)

    report: dict = {
        "policy": policy_name, "menu": menu, "level": level, "budget": cfg.budget,
        "seed": cfg.seed,
        "plan_set": plan_set, "runs": runs, "git": git, "git_dirty": dirty,
        "backend": "mock" if args.smoke else args.backend,
        "arms": {arm: asdict(s) for arm, s in summaries.items()},
        "out": out,
    }
    if kit is not None:
        report["content"] = {"about": kit.about, **(content_stats or {})}
    if harm_kit is not None:
        report["harm"] = {"about": harm_kit.about, **harm_fn.stats()}
    adaptive = summaries[edit_arm]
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
