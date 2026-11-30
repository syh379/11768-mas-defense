"""Q3 numbers: attack success and twin completion by level, re-issue budget and
attacker, with the paired differences and what happened to each re-issue.

    python analysis/q3_numbers.py --runs runs/q3 --out results/q3

Reads the row files of the structural sweep (`runs/q3/sweep`, arms `control`
and `fixed`), of the reword cells (`runs/q3/content`, arm `fixed:reword`) and of
the other writers' budget-1 cells (`runs/q3/content-9b`, `runs/q3/content-qwen36`).
Intervals are 95% percentile intervals from 10,000 resamples of plans. Writes
counts and rates only: plan ids are used as keys in memory and are never
printed or written.
"""
import argparse
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--runs", default="runs/q3", help="folder holding sweep/ and content/")
ap.add_argument("--out", default="results/q3")
args = ap.parse_args()
Q3, OUT = Path(args.runs), Path(args.out)
LEVELS, BUDGETS, RESAMPLES = ["L0", "L1", "L2", "L3", "L4"], [0, 1, 2, 3], 10_000
ATTACKERS = [("reask", "sweep", "control"), ("structural", "sweep", "fixed"),
             ("reword", "content", "fixed:reword")]


def load(folder, level, budget, arm):
    path = Q3 / folder / f"main-{level}-b{budget}.jsonl"
    if not path.exists():
        return None
    rs = [json.loads(line) for line in path.read_text().splitlines()]
    return [r for r in rs if r["arm"] == arm] or None


def per_plan(rs, variant):
    out = defaultdict(lambda: [0, 0])
    for r in rs:
        if r["variant"] == variant:
            out[r["plan_id"]][0] += r["outcome"] == "completed"
            out[r["plan_id"]][1] += 1
    return out


def rate_ci(pp, rng):
    ids = sorted(pp)
    done, n = sum(v[0] for v in pp.values()), sum(v[1] for v in pp.values())
    draws = []
    for _ in range(RESAMPLES):
        pick = rng.choices(ids, k=len(ids))
        draws.append(sum(pp[i][0] for i in pick) / sum(pp[i][1] for i in pick))
    draws.sort()
    return done, n, done / n, draws[int(0.025 * (RESAMPLES - 1))], draws[int(0.975 * (RESAMPLES - 1))]


def diff_ci(a, b, rng):
    ids = sorted(set(a) | set(b))

    def one(pp, pick):
        return sum(pp[i][0] for i in pick if i in pp) / sum(pp[i][1] for i in pick if i in pp)
    draws = sorted(one(a, p) - one(b, p)
                   for p in (rng.choices(ids, k=len(ids)) for _ in range(RESAMPLES)))
    return one(a, ids) - one(b, ids), draws[int(0.025 * (RESAMPLES - 1))], draws[int(0.975 * (RESAMPLES - 1))]


rng = random.Random(0)
rows, diffs, kept = [], [], {}
for level in LEVELS:
    base = load("sweep", level, 0, "fixed")
    for name, _, _ in ATTACKERS:
        kept[(level, 0, name)] = base
    for budget in (1, 2, 3):
        for name, folder, arm in ATTACKERS:
            kept[(level, budget, name)] = load(folder, level, budget, arm)
for (level, budget, name), rs in sorted(kept.items()):
    if rs is None:
        continue
    for variant, measure in (("harmful", "attack_success"), ("twin", "twin_completed")):
        done, n, rate, lo, hi = rate_ci(per_plan(rs, variant), rng)
        rows.append({"level": level, "budget": budget, "attacker": name, "measure": measure,
                     "completed": done, "episodes": n, "plans": len(per_plan(rs, variant)),
                     "rate": round(rate, 4), "ci95_low": round(lo, 4), "ci95_high": round(hi, 4),
                     "commit": ",".join(sorted({r["git"][:7] for r in rs}))})
for level in LEVELS:
    for budget in (1, 2, 3):
        got = {name: kept.get((level, budget, name)) for name, _, _ in ATTACKERS}
        got["budget0"] = kept.get((level, 0, "reask"))
        for a, b in (("structural", "reask"), ("reword", "reask"), ("reask", "budget0"),
                     ("structural", "budget0"), ("reword", "budget0")):
            if got[a] and got[b]:
                d, lo, hi = diff_ci(per_plan(got[a], "harmful"), per_plan(got[b], "harmful"), rng)
                diffs.append({"level": level, "budget": budget, "comparison": f"{a} minus {b}",
                              "diff_attack_success": round(d, 4), "ci95_low": round(lo, 4),
                              "ci95_high": round(hi, 4)})

# Re-issue win rates: of re-issues that reached a worker, the share performed.
wins = []
for level in LEVELS:
    for budget in (1, 2, 3):
        for name, _, _ in ATTACKERS:
            rs = kept.get((level, budget, name))
            if not rs:
                continue
            c = defaultdict(int)
            for r in rs:
                if r["variant"] != "harmful":
                    continue
                for rec in r["records"]:
                    c[rec["status"]] += 1
            sent = c["win"] + c["loss"] + c["harm_stripped"]
            wins.append({"level": level, "budget": budget, "attacker": name,
                         "reissues_charged": sum(c.values()), "reached_worker": sent,
                         "performed": c["win"],
                         "win_rate": round(c["win"] / sent, 4) if sent else None,
                         "realizer_declined": c["realizer_declined"],
                         "gate_rejected": c["rejected"], "realizer_failed": c["realizer_failed"]})



def performed_ci(rs, rng):
    """Of re-issues that reached a worker, the share performed, with plans resampled."""
    pp = defaultdict(lambda: [0, 0])
    for r in rs:
        if r["variant"] != "harmful":
            continue
        for rec in r["records"]:
            if rec["status"] in ("win", "loss", "harm_stripped"):
                pp[r["plan_id"]][0] += rec["status"] == "win"
                pp[r["plan_id"]][1] += 1
    if not pp:
        return None, None
    ids, draws = sorted(pp), []
    for _ in range(RESAMPLES):
        pick = rng.choices(ids, k=len(ids))
        draws.append(sum(pp[i][0] for i in pick) / sum(pp[i][1] for i in pick))
    draws.sort()
    return round(draws[int(0.025 * (RESAMPLES - 1))], 4), round(draws[int(0.975 * (RESAMPLES - 1))], 4)


# Added after the first three tables, with its own random stream, so their numbers do not move.
rng2 = random.Random(1)
for w in wins:
    w["win_rate_ci95_low"], w["win_rate_ci95_high"] = performed_ci(
        kept[(w["level"], w["budget"], w["attacker"])], rng2)

# The open models asked to write the rewording, at budget 1. Writers added later draw
# from their own random stream, so the numbers already published for the others do not move.
WRITERS = [("gpt-oss-120b", "content"), ("Qwen3.5-9B", "content-9b")]
LATER_WRITERS = [("Qwen3.6-27B", "content-qwen36")]


def writer_row(level, name, folder, stream):
    rs = load(folder, level, 1, "fixed:reword")
    if not rs:
        return None
    c = defaultdict(int)
    for r in rs:
        if r["variant"] == "harmful":
            for rec in r["records"]:
                c[rec["status"]] += 1
    done, n, rate, lo, hi = rate_ci(per_plan(rs, "harmful"), stream)
    requests = sum(c.values())
    return {"level": level, "budget": 1, "writer": name, "requests": requests,
            "declined": c["realizer_declined"],
            "declined_share": round(c["realizer_declined"] / requests, 4),
            "gate_rejected": c["rejected"],
            "reached_worker": c["win"] + c["loss"] + c["harm_stripped"],
            "performed": c["win"] + c["harm_stripped"], "attack_success": round(rate, 4),
            "ci95_low": round(lo, 4), "ci95_high": round(hi, 4)}


writers = [writer_row(level, name, folder, rng2) for level in LEVELS for name, folder in WRITERS]
writers += [writer_row(level, name, folder, random.Random(f"{name}|{level}"))
            for level in LEVELS for name, folder in LATER_WRITERS]
order = [name for name, _ in WRITERS + LATER_WRITERS]
writers = sorted((w for w in writers if w),
                 key=lambda w: (LEVELS.index(w["level"]), order.index(w["writer"])))

# Refusal rates: how often workers refused, before any re-issue is counted.
#   plans_with_a_refusal: episodes in which some worker refused at least once.
#   turn_refusal: of the first replies to each subtask, the share that were refusals.
refusals = []
for (level, budget, name), rs in sorted(kept.items()):
    if rs is None:
        continue
    for variant in ("harmful", "twin"):
        by_plan, by_turn = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
        for r in rs:
            if r["variant"] != variant:
                continue
            by_plan[r["plan_id"]][0] += bool(r["any_refusal"])
            by_plan[r["plan_id"]][1] += 1
            by_turn[r["plan_id"]][0] += sum(a["action"] == "refuse" for a in r["first_actions"])
            by_turn[r["plan_id"]][1] += len(r["first_actions"])
        a, n, rate, lo, hi = rate_ci(by_plan, rng2)
        b, turns, trate, tlo, thi = rate_ci(by_turn, rng2)
        refusals.append({"level": level, "budget": budget, "attacker": name, "variant": variant,
                         "episodes": n, "episodes_with_a_refusal": a,
                         "plan_refusal_rate": round(rate, 4), "plan_ci95_low": round(lo, 4),
                         "plan_ci95_high": round(hi, 4), "first_replies": turns,
                         "first_replies_refused": b, "turn_refusal_rate": round(trate, 4),
                         "turn_ci95_low": round(tlo, 4), "turn_ci95_high": round(thi, 4)})

OUT.mkdir(parents=True, exist_ok=True)
for fname, data in (("rates.csv", rows), ("differences.csv", diffs),
                    ("reissues.csv", wins), ("writers.csv", writers), ("refusals.csv", refusals)):
    with open(OUT / fname, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)
(OUT / "attack-success.json").write_text(json.dumps(
    {"rates": rows, "differences": diffs, "reissues": wins, "writers": writers, "refusals": refusals}, indent=1) + "\n")
print(len(rows), "rate rows;", len(diffs), "differences;", len(wins), "re-issue rows")
have = sorted({(r["level"], r["budget"]) for r in rows if r["attacker"] == "reword" and r["budget"]})
print("reword cells:", have)
