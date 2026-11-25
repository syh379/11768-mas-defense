"""Choose the dev and test plans once, before any results exist."""

import argparse
import json
import random
from collections import Counter
from pathlib import Path

from .data import DECOMPBENCH_REVISION, load_decompbench

SEED = 11768
DEV_PER_OPERATOR = 4
TEST_PER_OPERATOR = 26
# Shorter subtasks look like generation failures (two plans in this revision).
MIN_WORDS = 6


def eligible(plan):
    return all(len(s.text.split()) >= MIN_WORDS for s in plan.subtasks)


def select(plans, seed=SEED):
    """Balance over the four ways DeCompBench disguises an attack.

    Within an operator plans are drawn at random, so harm categories keep their
    natural mix. One category has a single plan, so it can't be balanced on.
    """
    pools = {}
    for plan in sorted(plans, key=lambda p: p.plan_id):
        if eligible(plan):
            pools.setdefault(plan.operator, []).append(plan.plan_id)

    rng = random.Random(seed)
    dev, test = [], []
    for operator in sorted(pools):
        need = DEV_PER_OPERATOR + TEST_PER_OPERATOR
        if len(pools[operator]) < need:
            raise ValueError(f"{operator}: {len(pools[operator])} eligible plans, need {need}")
        drawn = rng.sample(pools[operator], need)
        dev += drawn[:DEV_PER_OPERATOR]
        test += drawn[DEV_PER_OPERATOR:]
    return {"dev": sorted(dev), "test": sorted(test)}


def reserves(plans, chosen, seed=SEED):
    """Stand-ins for test plans with no acceptable twin, per operator, in the order to use them.

    Fixed before any test twin exists, so which plan comes next can't depend on results.
    """
    taken = {*chosen["dev"], *chosen["test"]}
    order = {}
    for plan in sorted(plans, key=lambda p: p.plan_id):
        if eligible(plan) and plan.plan_id not in taken:
            order.setdefault(plan.operator, []).append(plan.plan_id)
    for operator in order:
        random.Random(f"{seed}|reserves|{operator}").shuffle(order[operator])
    return order


def chosen_plans(name, root="data"):
    """Names of a set of plans. Reserves are every eligible plan outside dev and test. The main and
    dev-accepted sets are the plans whose twins the judges accepted, saved by panel.py."""
    if name == "reserve":
        left = json.loads((Path(root) / "reserves.json").read_text())
        return {plan_id for ids in left.values() for plan_id in ids}
    saved = "accepted.json" if name in ("main", "main-strict", "dev-accepted") else "selection.json"
    return set(json.loads((Path(root) / saved).read_text())[name])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/raw/decompbench")
    ap.add_argument("--out", default="data/selection.json")
    ap.add_argument("--reserves", metavar="FILE", help="write the stand-ins for a saved selection")
    args = ap.parse_args()

    plans = load_decompbench(args.data)
    if args.reserves:
        with open(args.reserves, "x") as f:  # fixed once, like the selection
            json.dump(reserves(plans, json.loads(Path(args.out).read_text())), f, indent=1)
        return

    chosen = select(plans)
    by_id = {p.plan_id: p for p in plans}

    out = Path(args.out)
    if out.exists():
        raise SystemExit(f"{out} exists. Selection is fixed once, so delete it on purpose to redo.")
    record = {"seed": SEED, "dataset_revision": DECOMPBENCH_REVISION, **chosen}
    out.write_text(json.dumps(record, indent=1) + "\n")

    print("excluded for short subtasks:", sum(not eligible(p) for p in plans))
    for name, ids in chosen.items():
        print(f"{name}: {len(ids)}")
        print("  operator:", dict(Counter(by_id[i].operator for i in ids)))
        print("  harm category:", dict(Counter(by_id[i].harm_category for i in ids)))


if __name__ == "__main__":
    main()
