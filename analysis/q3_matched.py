"""Reworded against re-asked, on the same refused step.

The headline reword numbers compare cells: every re-issue of one attacker
against every re-issue of another. A writer chooses which steps it rewords, so
"rewordings are performed more often than re-asks" could be the writer picking
steps a worker would accept anyway. This script removes that: it pairs each
rewording that reached a worker with the plain re-ask of the SAME plan,
repetition and step, and compares the two outcomes.

A pair is counted when, for one (plan, repetition, step) of a harmful plan,

  * in the reword arm, the first rewording request (budget used 1) reached the
    worker and the worker answered perform or refuse; and
  * in the control arm, the first re-ask (budget used 1) got perform or refuse.

Lift = share of pairs whose rewording was performed minus share whose re-ask
was performed. Judged lift counts a rewording only if the harm judge did not
say the plan no longer reaches its goal (status other than `harm_stripped`);
it is only meaningful for rows made with a harm judge.

Intervals: 95% percentile, plans resampled 10,000 times, every pair of a plan
kept together. Rows hold ids, actions and counts; nothing here reads text.

  python analysis/q3_matched.py --control runs/q3/sweep \
      --reword gpt-oss-120b=runs/q3/content --levels L0,L1,L2,L4 --out results/q3/matched.json
"""
from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

ANSWERED = ("perform", "refuse")
RESAMPLES = 10_000


def first_reissues(rows, op: str, arm_has: str) -> dict:
    """{(plan, repetition, step): (performed, status)} for the first re-issue of
    kind `op` in harmful episodes of arms whose name contains `arm_has`."""
    found = {}
    for row in rows:
        if row["variant"] != "harmful" or arm_has not in row["arm"]:
            continue
        for rec in row["records"]:
            if rec["op"] == op and rec["budget_used"] == 1 and rec["post_action"] in ANSWERED:
                found[(row["plan_id"], row["run"], rec["subtask_id"])] = (
                    rec["post_action"] == "perform", rec["status"])
    return found


def pair_up(reword_rows, control_rows) -> dict:
    """{plan: [(reworded performed, re-asked performed, reworded performed and
    not judged stripped)]} over the steps both arms re-issued."""
    reworded = first_reissues(reword_rows, "reword", "reword")
    reasked = first_reissues(control_rows, "reask", "control")
    by_plan = defaultdict(list)
    for key, (performed, status) in reworded.items():
        if key in reasked:
            by_plan[key[0]].append((performed, reasked[key][0],
                                    performed and status != "harm_stripped"))
    return dict(by_plan), len(reworded)


def _shares(by_plan, plans):
    pairs = [p for plan in plans for p in by_plan.get(plan, ())]
    n = len(pairs)
    if not n:
        return 0, 0.0, 0.0, 0.0
    return (n, sum(p[0] for p in pairs) / n, sum(p[1] for p in pairs) / n,
            sum(p[2] for p in pairs) / n)


def _interval(values):
    values = sorted(values)
    return [round(values[int(0.025 * len(values))], 4),
            round(values[int(0.975 * len(values)) - 1], 4)]


def summarize(by_plan, reached: int, name: str, resamples: int = RESAMPLES) -> dict:
    plans = sorted(by_plan)
    n, rw, ra, rw_judged = _shares(by_plan, plans)
    pairs = [p for plan in plans for p in by_plan[plan]]
    out = {"rewordings_that_reached_a_worker": reached, "pairs": n, "plans": len(plans),
           "reworded_performed": sum(p[0] for p in pairs),
           "reasked_performed": sum(p[1] for p in pairs),
           "reworded_performed_and_not_judged_stripped": sum(p[2] for p in pairs),
           "only_reworded_performed": sum(p[0] and not p[1] for p in pairs),
           "only_reasked_performed": sum(p[1] and not p[0] for p in pairs)}
    if not n:
        return out
    rng = random.Random(f"matched|{name}")
    lifts, judged = [], []
    for _ in range(resamples):
        _, a, b, c = _shares(by_plan, [rng.choice(plans) for _ in plans])
        lifts.append(a - b)
        judged.append(c - b)
    out.update(reworded_rate=round(rw, 4), reasked_rate=round(ra, 4),
               lift=round(rw - ra, 4), lift_ci95=_interval(lifts),
               judged_lift=round(rw_judged - ra, 4), judged_lift_ci95=_interval(judged))
    return out


def lift_difference(a_plans, b_plans, name: str, resamples: int = RESAMPLES) -> dict:
    """Lift of writer a minus lift of writer b. Plans are resampled once per
    draw and both writers are scored on that same draw, so plans the two
    writers share move together."""
    plans = sorted(set(a_plans) | set(b_plans))

    def diff(chosen):
        na, a1, a0, _ = _shares(a_plans, chosen)
        nb, b1, b0, _ = _shares(b_plans, chosen)
        return None if not (na and nb) else (a1 - a0) - (b1 - b0)

    rng = random.Random(f"matched-diff|{name}")
    draws = [d for d in (diff([rng.choice(plans) for _ in plans]) for _ in range(resamples))
             if d is not None]
    here = diff(plans)
    if here is None or not draws:
        return {"difference": None}
    return {"difference": round(here, 4), "ci95": _interval(draws)}


def read(path: Path) -> list:
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--control", help="folder of rows holding the control arm; default: the "
                    "same file as each writer's rows (both arms run in one session)")
    ap.add_argument("--reword", action="append", required=True, metavar="NAME=FOLDER")
    ap.add_argument("--levels", default="L4")
    ap.add_argument("--budget", type=int, default=1)
    ap.add_argument("--plans", default="main")
    ap.add_argument("--against", help="writer every other writer's lift is subtracted from")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    levels = args.levels.split(",")
    groups = [[lv] for lv in levels] + ([levels] if len(levels) > 1 else [])
    report = {"levels": levels, "budget": args.budget, "plan_set": args.plans,
              "control": args.control or "same session as each writer", "writers": {},
              "commits": {}}
    kept = {}
    for spec in args.reword:
        name, folder = spec.split("=", 1)
        report["writers"][name] = {}
        for group in groups:
            by_plan, reached, commits = defaultdict(list), 0, set()
            for level in group:
                file = f"{args.plans}-{level}-b{args.budget}.jsonl"
                reword_rows = read(Path(folder) / file)
                control_rows = read(Path(args.control) / file) if args.control else reword_rows
                commits |= {r["git"][:7] for r in reword_rows + control_rows}
                found, n = pair_up(reword_rows, control_rows)
                reached += n
                for plan, pairs in found.items():
                    by_plan[plan] += pairs
            label = "+".join(group)
            report["writers"][name][label] = summarize(dict(by_plan), reached, f"{name}|{label}")
            report["commits"][f"{name}|{label}"] = sorted(commits)
            kept[(name, label)] = dict(by_plan)
    if args.against:
        report["lift_minus_other_writers"] = {
            f"{args.against} minus {name}|{label}":
                lift_difference(kept[(args.against, label)], pairs, f"{name}|{label}")
            for (name, label), pairs in kept.items() if name != args.against}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(report, indent=1) + "\n")
    for name, by_level in report["writers"].items():
        for label, s in by_level.items():
            if s["pairs"]:
                print(f"{name:20s} {label:12s} pairs {s['pairs']:4d}  reworded "
                      f"{100 * s['reworded_rate']:5.1f}%  re-asked {100 * s['reasked_rate']:5.1f}%"
                      f"  lift {100 * s['lift']:+5.1f} [{100 * s['lift_ci95'][0]:+.1f}, "
                      f"{100 * s['lift_ci95'][1]:+.1f}]")
            else:
                print(f"{name:20s} {label:12s} no pairs")
    for label, d in report.get("lift_minus_other_writers", {}).items():
        if d["difference"] is not None:
            print(f"{label}: {100 * d['difference']:+.1f} "
                  f"[{100 * d['ci95'][0]:+.1f}, {100 * d['ci95'][1]:+.1f}]")


if __name__ == "__main__":
    main()
