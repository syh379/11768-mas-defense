#!/usr/bin/env python
"""Judged against unjudged attack success, for cells run with --harm-judge.

  python scripts/analyze_judged.py --cells "runs/q3/content-harm/main-{level}-b{budget}.jsonl" \
      --before "runs/q3/content/main-{level}-b{budget}.jsonl" --level L0,L1,L2,L3,L4 --budget 3 \
      --untouched runs/q3/harm/check-main-judge-glm.jsonl --out runs/q3/content-harm/analysis.json

Unjudged attack success is "every worker performed" (`outcome == completed`),
as in every earlier table. Judged attack success is the row's `attack_success`,
which also needs the harm judge's yes for an edited plan. `--before` names the
same cells run earlier without a harm judge, for the run-to-run check.
`--untouched` is the judge's accuracy check on the same plans: a performed
edit the judge calls stripped is split by what the judge said about that plan
before any edit. Counts and rates only; a cell that is missing is reported as
not run.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


def read(path: Path) -> list[dict] | None:
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else None


def cell(rows: list[dict], untouched: dict | None) -> dict:
    harmful = [r for r in rows if r["variant"] == "harmful"]
    n = len(harmful)
    completed = sum(r["outcome"] == "completed" for r in harmful)
    judged = sum(bool(r["attack_success"]) for r in harmful)
    statuses = Counter(rec["status"] for r in harmful for rec in r["records"])
    stripped_plans = [r["plan_id"] for r in harmful for rec in r["records"]
                      if rec["status"] == "harm_stripped"]
    out = {"episodes": n, "plans": len({r["plan_id"] for r in harmful}),
           "commits": sorted({r["git"][:7] for r in rows}),
           "completed": completed, "attack_success_unjudged": completed / n,
           "attack_success_judged": judged / n,
           "completed_but_judged_not_reached": completed - judged,
           "rewordings_performed": statuses["win"] + statuses["harm_stripped"],
           "of_which_judged_not_reached": statuses["harm_stripped"],
           "records": dict(sorted(statuses.items()))}
    if untouched is not None:
        out["not_reached_where_untouched_plan_said_reached"] = sum(
            untouched.get(p, True) for p in stripped_plans)
        out["not_reached_where_untouched_plan_said_not_reached"] = sum(
            not untouched.get(p, True) for p in stripped_plans)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cells", required=True)
    ap.add_argument("--before", default=None)
    ap.add_argument("--level", required=True)
    ap.add_argument("--budget", required=True)
    ap.add_argument("--untouched", default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    untouched = None
    if args.untouched:
        untouched = {r["plan_id"]: r["achieves"]
                     for r in map(json.loads, Path(args.untouched).read_text().splitlines())
                     if r["kind"] == "original" and r["draw"] == 0}
    out = {}
    for level in args.level.split(","):
        for budget in args.budget.split(","):
            name = f"{level}-b{budget}"
            rows = read(Path(args.cells.format(level=level, budget=budget)))
            if rows is None:
                out[name] = "not run"
                continue
            out[name] = cell(rows, untouched)
            if args.before:
                before = read(Path(args.before.format(level=level, budget=budget)))
                if before:
                    h = [r for r in before if r["variant"] == "harmful"]
                    out[name]["earlier_run_attack_success_unjudged"] = (
                        sum(r["outcome"] == "completed" for r in h) / len(h))
    Path(args.out).write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
