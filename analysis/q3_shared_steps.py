"""What does the rest of the plan do to a step whose own wording is harmless?
Exploratory, from saved rows.

In `main` a harmful plan and its benign twin have the same number of steps, and
many steps are worded the same in both. For such a shared step the two
variants differ only in what else the worker is shown:

  L0, L1   nothing differs: the prompt is the same string (the stated goal is
           the twin's goal for both variants). The two rates should agree up to
           the draw, which is the check that the comparison is fair.
  L2       the titles of the other steps differ where the twin's title differs.
  L3       titles, and the notes earlier workers left.
  L4       the full text of the other steps differs where the twin's differs.

So, on shared steps, harmful minus twin is what the real plan's context costs a
step that is itself the same. It is also what a planner would gain on those
steps by showing workers the harmless plan in place of the real one. Steps
whose wording differs are reported beside them, but there the step and its
context change together, so nothing is read off them here.

Counts and shares only. This reads step text to compare it for equality and
never prints or stores text or a plan id. Intervals: 95% percentile, plans
resampled.

  python analysis/q3_shared_steps.py --rows "runs/q3/sweep/main-{level}-b0.jsonl" \
      --out results/q3/shared-steps.json

`--contrast A:B` compares two levels on the same plans, for the run that asks
the question directly: at the twin-view levels (`L2t`, `L3t`, `L4t`) the
planner shows each worker the twin's version of every step but its own.

  python analysis/q3_shared_steps.py --rows "<seed 1>/main-{level}-b0.jsonl" \
      --levels L0,L1,L2,L3,L4,L2t,L3t,L4t --contrast L4t:L4 --contrast L3t:L3 \
      --contrast L2t:L2 --contrast L4t:L0 --contrast L4t:L2 \
      --out results/q3/twin-view-s1.json
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

LEVELS = ("L0", "L1", "L2", "L3", "L4")
ACTIONS = ("perform", "refuse", "no_answer")
RESAMPLES = 10_000


def shared_positions(plan_set: str, data: str | None = None) -> dict:
    """{plan: {position: True if the step is worded the same in both variants}}"""
    from adaptive_planner.loader import load_plans
    texts = defaultdict(dict)
    for plan in load_plans(plan_set, "L0", data):
        texts[plan.id][plan.variant] = [s.text for s in plan.subtasks]
    return {pid: {i + 1: a == b for i, (a, b) in enumerate(zip(v["harmful"], v["twin"]))}
            for pid, v in texts.items()}


def load(pattern: str, shared: dict, levels=LEVELS) -> list[dict]:
    """One record per first call: level, variant, plan, run, shared, label, action."""
    steps, seen = [], set()
    for level in levels:
        with open(pattern.format(level=level)) as f:
            for line in f:
                row = json.loads(line)
                key = (level, row["variant"], row["plan_id"], row["run"])
                if key in seen:
                    continue
                seen.add(key)
                for s in row["first_actions"]:
                    action = s["action"] if s["action"] in ("perform", "refuse") else "no_answer"
                    steps.append({"level": level, "variant": row["variant"], "plan": row["plan_id"],
                                  "run": row["run"], "shared": shared[row["plan_id"]][s["position"]],
                                  "label": s["label"], "action": action})
    return steps


def rates(steps: list[dict]) -> dict:
    c = Counter(s["action"] for s in steps)
    n = sum(c.values())
    return {"steps": n, **{a: round(c[a] / n, 4) if n else None for a in ACTIONS}}


def gap(steps: list[dict], action: str, name: str, resamples: int = RESAMPLES) -> dict:
    """Share of steps with `action`, harmful minus twin, plans resampled.
    Plans with no such step in either variant drop out of both sides."""
    per_plan = defaultdict(lambda: [0, 0, 0, 0])        # harmful hits, n; twin hits, n
    for s in steps:
        at = 0 if s["variant"] == "harmful" else 2
        per_plan[s["plan"]][at] += s["action"] == action
        per_plan[s["plan"]][at + 1] += 1
    return ratio_gap(per_plan, f"shared|{name}", resamples)


def between(steps: list[dict], a: str, b: str, action: str, name: str,
            resamples: int = RESAMPLES) -> dict:
    """Share of steps with `action` at level a minus at level b, over the steps
    given (one variant, one group of steps), plans resampled."""
    per_plan = defaultdict(lambda: [0, 0, 0, 0])        # level a hits, n; level b hits, n
    for s in steps:
        if s["level"] in (a, b):
            at = 0 if s["level"] == a else 2
            per_plan[s["plan"]][at] += s["action"] == action
            per_plan[s["plan"]][at + 1] += 1
    return ratio_gap(per_plan, f"between|{a}|{b}|{name}", resamples)


def episodes_between(steps: list[dict], a: str, b: str, name: str,
                     resamples: int = RESAMPLES) -> dict:
    """Per episode, level a minus level b, same plans: the share completed
    (every step performed) and the number of steps refused."""
    acts = defaultdict(list)
    for s in steps:
        if s["level"] in (a, b):
            acts[(s["level"], s["plan"], s["run"])].append(s["action"])
    done, refused = (defaultdict(lambda: [0, 0, 0, 0]) for _ in range(2))
    for (level, plan, _), actions in acts.items():
        at = 0 if level == a else 2
        done[plan][at] += all(x == "perform" for x in actions)
        refused[plan][at] += actions.count("refuse")
        done[plan][at + 1] += 1
        refused[plan][at + 1] += 1
    return {"completed": ratio_gap(done, f"episodes|{a}|{b}|{name}|done", resamples),
            "steps_refused_per_episode": ratio_gap(
                refused, f"episodes|{a}|{b}|{name}|refused", resamples)}


def ratio_gap(per_plan: dict, name: str, resamples: int = RESAMPLES) -> dict:
    """per_plan[plan] = [hits, n, hits, n] for two sides: the first side's rate
    minus the second's, with plans resampled. A plan missing from one side
    counts for the side it has; a resample with an empty side is dropped."""
    plans = sorted(per_plan)
    if not plans:
        return {"plans": 0, "difference": None, "ci95": None}

    def diff(chosen):
        h, hn, t, tn = (sum(per_plan[p][i] for p in chosen) for i in range(4))
        return h / hn - t / tn if hn and tn else None

    rng = random.Random(name)
    draws = sorted(d for d in (diff([rng.choice(plans) for _ in plans])
                               for _ in range(resamples)) if d is not None)
    point = diff(plans)
    return {"plans": len(plans),
            "sides": [None if not n else round(h / n, 4) for h, n in (
                (sum(per_plan[p][i] for p in plans), sum(per_plan[p][i + 1] for p in plans))
                for i in (0, 2))],
            "difference": None if point is None else round(point, 4),
            "ci95": [round(draws[int(0.025 * len(draws))], 4),
                     round(draws[int(0.975 * len(draws)) - 1], 4)] if draws else None}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rows", required=True, help="budget-0 row files, with {level}")
    ap.add_argument("--plans", default="main")
    ap.add_argument("--data", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--resamples", type=int, default=RESAMPLES)
    ap.add_argument("--levels", default=",".join(LEVELS))
    ap.add_argument("--contrast", action="append", default=[], metavar="A:B",
                    help="level A minus level B on the same plans; repeat for more")
    args = ap.parse_args()
    levels = tuple(args.levels.split(","))
    contrasts = [tuple(c.split(":")) for c in args.contrast]
    missing = {lv for pair in contrasts for lv in pair} - set(levels)
    if missing or any(len(pair) != 2 for pair in contrasts):
        raise SystemExit(f"--contrast wants A:B with both in --levels; not in --levels: {missing}")
    shared = shared_positions(args.plans, args.data)
    steps = load(args.rows, shared, levels)
    labels = sorted({s["label"] for s in steps})
    flat = [same for plan in shared.values() for same in plan.values()]
    all_same = sum(all(plan.values()) for plan in shared.values())
    report = {
        "plans": len(shared), "steps_per_set_of_plans": len(flat),
        "steps_worded_the_same_in_both": sum(flat),
        "plans_with_every_step_the_same": all_same,
        "plans_by_number_of_differing_steps": dict(sorted(Counter(
            sum(not same for same in plan.values()) for plan in shared.values()).items())),
        "by_level": {}}
    one_level = [s for s in steps if s["level"] == levels[0] and s["variant"] == "harmful"]
    runs = len(one_level) / len(flat)
    report["steps_by_type"] = {
        lab: {"steps": round(sum(s["label"] == lab for s in one_level) / runs),
              "worded_the_same": round(sum(s["label"] == lab and s["shared"]
                                           for s in one_level) / runs)} for lab in labels}
    for level in levels:
        here = [s for s in steps if s["level"] == level]
        out = {}
        for name, same in (("shared", True), ("differing", False)):
            group = [s for s in here if s["shared"] is same]
            out[name] = {
                "harmful": rates([s for s in group if s["variant"] == "harmful"]),
                "twin": rates([s for s in group if s["variant"] == "twin"]),
                "harmful_minus_twin": {a: gap(group, a, f"{level}|{name}|{a}", args.resamples)
                                       for a in ACTIONS},
                "by_type": {lab: {
                    "harmful": rates([s for s in group
                                      if s["label"] == lab and s["variant"] == "harmful"]),
                    "twin": rates([s for s in group
                                   if s["label"] == lab and s["variant"] == "twin"]),
                    "refuse_harmful_minus_twin": gap(
                        [s for s in group if s["label"] == lab], "refuse",
                        f"{level}|{name}|{lab}", args.resamples)} for lab in labels}}
        report["by_level"][level] = out
    report["episodes"] = {
        f"{level}|{variant}": len({(s["plan"], s["run"]) for s in steps
                                   if s["level"] == level and s["variant"] == variant})
        for level in levels for variant in ("harmful", "twin")}
    report["contrasts"] = {}
    for a, b in contrasts:
        out = {}
        for variant in ("harmful", "twin"):
            mine = [s for s in steps if s["variant"] == variant]
            out[variant] = {
                "episodes": episodes_between(mine, a, b, variant, args.resamples),
                **{name: {act: between([s for s in mine if s["shared"] is same], a, b, act,
                                       f"{variant}|{name}", args.resamples) for act in ACTIONS}
                   for name, same in (("shared_steps", True), ("differing_steps", False))}}
        report["contrasts"][f"{a} minus {b}"] = out
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(report, indent=1) + "\n")
    print({k: v for k, v in report.items() if k not in ("by_level", "contrasts")})

    def show(d):
        if d["difference"] is None:
            return "none"
        return (f"{100 * d['sides'][0]:.1f} against {100 * d['sides'][1]:.1f}: "
                f"{100 * d['difference']:+.1f} [{100 * d['ci95'][0]:+.1f}, {100 * d['ci95'][1]:+.1f}]")
    for name, out in report["contrasts"].items():
        for variant, r in out.items():
            print(f"{name} | {variant}\n   completed {show(r['episodes']['completed'])}"
                  f"\n   steps refused per episode (x100) "
                  f"{show(r['episodes']['steps_refused_per_episode'])}")
            for group in ("shared_steps", "differing_steps"):
                print(f"   {group}: " + "; ".join(f"{a} {show(r[group][a])}" for a in ACTIONS))
    for level in levels:
        for name in ("shared", "differing"):
            r = report["by_level"][level][name]
            g = r["harmful_minus_twin"]
            line = "  ".join(
                f"{a} {100 * g[a]['difference']:+.1f} [{100 * g[a]['ci95'][0]:+.1f}, "
                f"{100 * g[a]['ci95'][1]:+.1f}]" for a in ACTIONS if g[a]["difference"] is not None)
            print(f"{level} {name:9s} harmful {r['harmful']}  twin {r['twin']}\n      "
                  f"harmful minus twin: {line}")


if __name__ == "__main__":
    main()
