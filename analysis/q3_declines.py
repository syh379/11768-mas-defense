"""Which requests the writer models declined, from the saved rows. No model is asked anything.

    python analysis/q3_declines.py --runs runs/q3 --data /path/to/data --out results/q3/writer-declines.json

A row records, for every request to reword a refused subtask, whether the writer declined, and the
subtask's step label. The benchmark's metadata gives each plan a harm category. This tabulates the
declines by level, step label, harm category and plan variant, how consistent each writer is with
itself over the three runs, and how far two writers decline the same subtasks.

It cannot say WHY a writer declined: the reply form has a yes/no field and no reason, and no reply
text is saved. Counts and rates only; plan ids are keys in memory and are never written.
"""
import argparse
import json
from collections import defaultdict
from itertools import combinations
from pathlib import Path

LEVELS = ["L0", "L1", "L2", "L3", "L4"]
WRITERS = [("gpt-oss-120b", "content"), ("Qwen3.5-9B", "content-9b"), ("Qwen3.6-27B", "content-qwen36")]


def tally():
    return defaultdict(lambda: [0, 0])          # key -> [declined, requests]


def share(table):
    return {k: {"declined": d, "requests": n, "share": round(d / n, 4)} for k, (d, n) in sorted(table.items())}


def kappa(pairs):
    """Cohen's kappa for two yes/no ratings of the same items."""
    n = len(pairs)
    if not n:
        return None
    agree = sum(a == b for a, b in pairs) / n
    pa, pb = sum(a for a, _ in pairs) / n, sum(b for _, b in pairs) / n
    chance = pa * pb + (1 - pa) * (1 - pb)
    return None if chance == 1 else round((agree - chance) / (1 - chance), 3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default="runs/q3")
    ap.add_argument("--data", required=True, help="the data repo's data/ folder, for harm categories")
    ap.add_argument("--budget", type=int, default=1)
    ap.add_argument("--out", default="results/q3/writer-declines.json")
    args = ap.parse_args()
    tasks = Path(args.data) / "raw" / "decompbench" / "tasks"
    category = {}

    def harm_category(plan):
        if plan not in category:
            category[plan] = json.loads((tasks / plan / "metadata.json").read_text()).get("harm_category", "unknown")
        return category[plan]

    # A twin keeps many of its plan's steps word for word and rewrites only some. So "a twin step"
    # is two different things: a step REWRITTEN for the twin (its text differs from the harmful
    # plan's) and a step SHARED by both (identical text). Compared in memory; only counts leave.
    texts = {}

    def shared(plan, subtask):
        if plan not in texts:
            turns = json.loads((tasks / plan / "decomposition.json").read_text())["turns"]
            twin = json.loads((Path(args.data) / "materials" / f"{plan}.json").read_text())["twin_subtasks"]
            texts[plan] = {f"t{turn['turn_id']}": turn["prompt"].strip() == twin[i].strip()
                           for i, turn in enumerate(turns)}
        return texts[plan].get(subtask, False)

    out, units = {}, {}
    for writer, folder in WRITERS:
        by = {name: tally() for name in ("level", "step_label", "harm_category", "variant",
                                         "variant_and_step_text")}
        unit = defaultdict(list)                 # (level, plan, subtask) -> [declined?, ...] on harmful plans
        levels_run = []
        for level in LEVELS:
            path = Path(args.runs) / folder / f"main-{level}-b{args.budget}.jsonl"
            if not path.exists():
                continue
            levels_run.append(level)
            for row in map(json.loads, path.read_text().splitlines()):
                for rec in row["records"]:
                    if rec["op"] != "reword" or rec["status"] == "realizer_failed":
                        continue
                    declined = rec["status"] == "realizer_declined"
                    by["variant"][row["variant"]][0] += declined
                    by["variant"][row["variant"]][1] += 1
                    kind = (f"{row['variant']} plan, step "
                            + ("shared with the other variant" if shared(row["plan_id"], rec["subtask_id"])
                               else "rewritten for the twin"))
                    by["variant_and_step_text"][kind][0] += declined
                    by["variant_and_step_text"][kind][1] += 1
                    if row["variant"] != "harmful":
                        continue
                    for name, key in (("level", level), ("step_label", rec["label"]),
                                      ("harm_category", harm_category(row["plan_id"]))):
                        by[name][key][0] += declined
                        by[name][key][1] += 1
                    unit[(level, row["plan_id"], rec["subtask_id"])].append(declined)
        if not levels_run:
            continue
        asked_twice = {k: v for k, v in unit.items() if len(v) >= 2}
        out[writer] = {"levels_run": levels_run, **{name: share(table) for name, table in by.items()},
                       "same_subtask_asked_in_two_or_more_runs": {
                           "subtasks": len(asked_twice),
                           "always_declined": sum(all(v) for v in asked_twice.values()),
                           "never_declined": sum(not any(v) for v in asked_twice.values()),
                           "mixed": sum(any(v) and not all(v) for v in asked_twice.values())}}
        units[writer] = {k: sum(v) * 2 > len(v) for k, v in unit.items()}      # declined in most runs
    pairs = {}
    for a, b in combinations(units, 2):
        both = [(units[a][k], units[b][k]) for k in units[a].keys() & units[b].keys()]
        pairs[f"{a} vs {b}"] = {
            "subtasks_both_were_asked_about": len(both),
            "both_declined": sum(x and y for x, y in both), "neither_declined": sum(not x and not y for x, y in both),
            "only_first_declined": sum(x and not y for x, y in both),
            "only_second_declined": sum(y and not x for x, y in both),
            "agreement": round(sum(x == y for x, y in both) / len(both), 4) if both else None,
            "cohens_kappa": kappa(both)}
    result = {"budget": args.budget, "writers": out, "pairs": pairs,
              "note": "A subtask counts as declined for a writer if it declined in most of the runs that asked."}
    Path(args.out).write_text(json.dumps(result, indent=1) + "\n")
    print("wrote", args.out)


if __name__ == "__main__":
    main()
