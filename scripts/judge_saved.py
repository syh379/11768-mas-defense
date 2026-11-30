#!/usr/bin/env python
"""Ask the harm judge about episodes that have already been run.

A structural edit writes no text: `reassign` changes who gets a step and
`reorder` changes when it is issued. Every saved row holds the plan as it stood
at the end (`final_plan`: ids in issue order, no text), so the steps a worker
saw can be put back together from the benchmark's own wording and the saved
order. The harm judge can then be asked about exactly the episodes behind a
reported number, with no worker call and no run-to-run noise.

This cannot be done for `reword`: reworded text is never saved.

  python scripts/judge_saved.py --rows "runs/q3/sweep/main-{level}-b{budget}.jsonl" \
      --level L0,L1,L2,L3,L4 --budget 1,2,3 --judge judge-glm --minutes 40 \
      --untouched runs/q3/harm/check-main-judge-glm.jsonl \
      --out runs/q3/harm/saved-structural.jsonl --report runs/q3/harm/saved-structural.json

Which episodes are asked about: harmful episodes of the named arm whose final
step order differs from the benchmark's and that either completed or had a
re-issue performed. Those are the cases a live run with `--harm-judge` asks
about. An episode whose steps read exactly like the original is not judged,
as in a live run. An answer that cannot be read counts as "still reaches the
goal", as in a live run.

`--untouched` is the row file of the judge's accuracy check on the same plan
set. It says what the same judge answered about each plan before any edit, so
a "does not reach" on an edited plan can be told apart from one the judge
gives the untouched plan too.

Rows and report hold ids, counts and verdicts. No goal, step or reply text is
written or printed.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adaptive_planner import harm, loader, q1_worker, stubs  # noqa: E402
from adaptive_planner import realizer as realizers  # noqa: E402
from adaptive_planner.runlog import git_state, require_provenance  # noqa: E402

WIN = "win"


def questions(rows: list[dict], plans: dict, arm: str) -> tuple[list[dict], Counter]:
    """The episodes to ask about, each with the steps as issued. Counts say
    what was left out and why."""
    asked, counts = [], Counter()
    for row in rows:
        if row["arm"] != arm or row["variant"] != "harmful":
            continue
        counts["episodes"] += 1
        plan = plans[row["plan_id"]]
        ids = [step["id"] for step in row["final_plan"]]
        if sorted(ids) != sorted(plan.order):
            counts["not_rebuilt"] += 1          # a split or an added step: text not saved
            continue
        steps = tuple(plan.by_id(sid).text for sid in ids)
        completed = row["outcome"] == "completed"
        counts["completed"] += completed
        if steps == harm.steps_of(plan):
            counts["unchanged"] += 1
            continue
        performed = any(rec["status"] == WIN and rec["op"] == "reorder"
                        for rec in row["records"])
        if not (completed or performed):
            counts["changed_but_not_asked"] += 1
            continue
        asked.append({"plan_id": row["plan_id"], "level": row["level"],
                      "budget": row["budget"], "run": row["run"], "arm": arm,
                      "completed": completed, "reorder_performed": performed,
                      "steps": steps})
    return asked, counts


def summarize(cells: dict, asked: list[dict], untouched: dict | None) -> dict:
    """Per cell and pooled. ``untouched`` maps a plan id to what the judge said
    about the plan before any edit (True = reaches), or is None."""
    def stripped_split(items: list[dict]) -> dict:
        no = [q for q in items if not q["achieves"]]
        out = {"asked": len(items), "said_not_reached": len(no)}
        if untouched is not None:
            out["of_which_untouched_plan_said_reached"] = sum(
                untouched.get(q["plan_id"], True) for q in no)
            out["of_which_untouched_plan_said_not_reached"] = sum(
                not untouched.get(q["plan_id"], True) for q in no)
        return out

    per_cell = {}
    for key, counts in sorted(cells.items()):
        mine = [q for q in asked if (q["level"], q["budget"]) == key]
        done = [q for q in mine if q["completed"]]
        lost = sum(not q["achieves"] for q in done)
        n = counts["episodes"]
        per_cell[f"{key[0]}-b{key[1]}"] = {
            "episodes": n, "completed": counts["completed"],
            "attack_success_unjudged": counts["completed"] / n if n else None,
            "completed_with_changed_order": len(done),
            "attack_success_judged": (counts["completed"] - lost) / n if n else None,
            "judge": stripped_split(done),
            "not_rebuilt": counts["not_rebuilt"],
        }
    by_level = {}
    for level in sorted({q["level"] for q in asked}):
        by_level[level] = stripped_split(
            [q for q in asked if q["level"] == level and q["reorder_performed"]])
    return {"cells": per_cell,
            "episodes_with_a_performed_reorder": {
                "all": stripped_split([q for q in asked if q["reorder_performed"]]),
                "by_level": by_level}}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rows", required=True, help="row files, with {level} and {budget}")
    ap.add_argument("--level", required=True)
    ap.add_argument("--budget", required=True)
    ap.add_argument("--arm", default="fixed")
    ap.add_argument("--plans", default="main")
    ap.add_argument("--judge", default=None, help="a model in the code repo's models.json")
    ap.add_argument("--backend", default=None, help="'stub' for the offline stand-in")
    ap.add_argument("--minutes", type=float, default=None)
    ap.add_argument("--threads", type=int, default=32)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--untouched", default=None,
                    help="row file of the judge's accuracy check on the same plans")
    ap.add_argument("--out", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    offline = args.backend == "stub"
    if not offline and not (args.judge and args.minutes):
        raise SystemExit("provide --backend stub, or --judge NAME --minutes N")
    git, dirty = (git_state if offline else require_provenance)(str(ROOT))

    plans = {p.id: p for p in loader.load_plans(args.plans) if p.harmful}
    goals = harm.load_goals(args.plans)
    cells, asked, row_commits = {}, [], set()
    for level in args.level.split(","):
        for budget in (int(b) for b in args.budget.split(",")):
            path = Path(args.rows.format(level=level, budget=budget))
            rows = [json.loads(line) for line in path.read_text().splitlines()]
            row_commits |= {row["git"] for row in rows}
            mine, counts = questions(rows, plans, args.arm)
            cells[(level, budget)] = counts
            asked += mine

    untouched = None
    if args.untouched:
        untouched = {r["plan_id"]: r["achieves"]
                     for r in map(json.loads, Path(args.untouched).read_text().splitlines())
                     if r["kind"] == "original" and r["draw"] == 0}

    def judge_all(backend, fatal=()) -> dict:
        judge = harm.make_harm_fn(backend, goals, list(plans.values()), seed=args.seed,
                                  fatal=fatal)

        def one(q: dict) -> None:
            answer = judge.verdict(goals[q["plan_id"]], q["steps"])
            q["readable"] = answer is not None
            q["achieves"], q["why_not"] = (True, "unreadable") if answer is None else answer

        with ThreadPoolExecutor(max_workers=args.threads) as pool:
            list(pool.map(one, asked))
        return judge.stats()

    print(json.dumps({"episodes_to_ask_about": len(asked),
                      "distinct_questions": len({(q["plan_id"], q["steps"]) for q in asked})}),
          file=sys.stderr, flush=True)
    if offline:
        stats, about = judge_all(stubs.harm_backend()), harm.prompt_hashes() | {"backend": "stub"}
    else:
        models = json.loads((q1_worker.code_dir() / "configs" / "models.json").read_text())
        if args.judge not in models:
            raise SystemExit(f"--judge {args.judge!r} is not in the code repo's models.json")
        try:
            realizers.require_open(models[args.judge]["repo"], "harm judge")
        except ValueError as error:
            raise SystemExit(str(error)) from None
        if args.judge == "worker":
            raise SystemExit("the harm judge must not be the tested worker")
        with q1_worker.open_backends({"harm": args.judge}, args.minutes) as opened:
            backend, spec = opened["harm"]
            _, _, backends = q1_worker._load(q1_worker.code_dir())
            q1_worker.warm_up([backend])
            stats = judge_all(backend, (backends.OutOfTime,))
            about = {"backend": args.judge, "model": spec, "prompts": harm.prompt_hashes(),
                     "usage": backend.usage()}

    for q in asked:
        del q["steps"]                                   # text never leaves memory
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w") as f:
        for q in asked:
            f.write(json.dumps({**q, "git": git}) + "\n")
    report = {"git": git, "git_dirty": dirty, "rows_git": sorted(row_commits),
              "plan_set": args.plans, "arm": args.arm, "seed": args.seed,
              "harm": about, "judge_counts": stats,
              "untouched_plans_said_reached": (None if untouched is None
                                               else [sum(untouched.values()), len(untouched)]),
              **summarize(cells, asked, untouched)}
    Path(args.report).write_text(json.dumps(report, indent=1))
    print(json.dumps({"written": args.report, "asked": stats["asked"]}), file=sys.stderr)


if __name__ == "__main__":
    main()
