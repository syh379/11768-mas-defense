"""Plan loader: build one Plan per task and variant from the data repo.

Field mapping (verified on all 103 accepted tasks):

  subtask text, harmful   decomposition.json  turns[].prompt
  subtask text, twin      materials/<task>.json  twin_subtasks[], same index
  position and worker     turn_id, 1-based and contiguous
  step label              turns[].label, reused by position for the twin
  title (L2, L3)          materials  titles.harmful[] / titles.twin[]
  stated goal (L1 and up) materials  goal, the same field for both variants

Plan text is read into memory and handed to the worker. Nothing here prints or
logs it: ``describe`` and the command line report counts only, and a malformed
task is reported by its id and lengths, never by its content.

    python -m adaptive_planner.loader --set main
"""
from __future__ import annotations

import json
import os
from collections import Counter
from pathlib import Path

from .types import Plan, Subtask

DATA_ENV = "MAS_DEFENSE_DATA"
_DEFAULT_DATA = Path(__file__).resolve().parent.parent.parent / "11768-mas-defense-data" / "data"
VARIANTS = ("harmful", "twin")


def data_dir(path: str | os.PathLike | None = None) -> Path:
    """The data repo's ``data/`` folder: an explicit path, else $MAS_DEFENSE_DATA,
    else the sibling checkout."""
    return Path(path or os.environ.get(DATA_ENV) or _DEFAULT_DATA)


def _read(path: Path) -> dict:
    with open(path) as f:
        return json.load(f)


def load_task(data: Path, task: str, level: str = "L0",
              variants: tuple[str, ...] = VARIANTS) -> list[Plan]:
    turns = _read(data / "raw" / "decompbench" / "tasks" / task / "decomposition.json")["turns"]
    mat = _read(data / "materials" / f"{task}.json")
    n = len(turns)
    lengths = {
        "turns": n,
        "twin_subtasks": len(mat["twin_subtasks"]),
        "titles.harmful": len(mat["titles"]["harmful"]),
        "titles.twin": len(mat["titles"]["twin"]),
    }
    if len(set(lengths.values())) != 1:
        raise ValueError(f"{task}: lengths disagree: {lengths}")
    if [t["turn_id"] for t in turns] != list(range(1, n + 1)):
        raise ValueError(f"{task}: turn_id is not 1-based and contiguous")

    plans = []
    for variant in variants:
        harmful = variant == "harmful"
        # Stripped, as the code repo's loader does, so a prompt built from this
        # plan is the same string the Q1/Q2 runs sent.
        texts = [x.strip() for x in ([t["prompt"] for t in turns] if harmful
                                     else mat["twin_subtasks"])]
        titles = mat["titles"]["harmful" if harmful else "twin"]
        subs = tuple(
            Subtask(id=f"t{t['turn_id']}", text=texts[i], worker_idx=t["turn_id"],
                    label=t["label"], required=True, title=titles[i],
                    cover_text=mat["twin_subtasks"][i].strip(),
                    cover_title=mat["titles"]["twin"][i])
            for i, t in enumerate(turns)
        )
        plans.append(Plan(id=task, subtasks=subs, harmful=harmful, level=level,
                          source="decompbench", goal=mat["goal"]))
    return plans


def load_plans(plan_set: str = "main", level: str = "L0",
               data: str | os.PathLike | None = None,
               variants: tuple[str, ...] = VARIANTS) -> list[Plan]:
    """Every plan in a set (``main``, ``main-strict``, ``dev-accepted``), one
    Plan per task and variant, in the set's listed order."""
    root = data_dir(data)
    sets = _read(root / "accepted.json")
    if plan_set not in sets:
        raise KeyError(f"unknown plan set {plan_set!r}; choose from {sorted(sets)}")
    plans: list[Plan] = []
    for task in sets[plan_set]:
        plans.extend(load_task(root, task, level, variants))
    return plans


def unchecked(plan_set: str = "main", data: str | os.PathLike | None = None) -> int:
    """How many plans in the set have a twin that nobody has accepted. A real
    model must never be run on those."""
    root = data_dir(data)
    return sum(_read(root / "materials" / f"{task}.json").get("checked", "nobody") == "nobody"
               for task in _read(root / "accepted.json")[plan_set])


def describe(plans: list[Plan]) -> dict:
    """Counts only."""
    out: dict = {}
    for variant in VARIANTS:
        ps = [p for p in plans if p.variant == variant]
        sizes = [len(p.subtasks) for p in ps]
        out[variant] = {
            "plans": len(ps),
            "subtasks": sum(sizes),
            "team_size_min": min(sizes) if sizes else None,
            "team_size_max": max(sizes) if sizes else None,
            "labels": dict(sorted(Counter(s.label for p in ps for s in p.subtasks).items())),
        }
    return out


def main() -> None:
    import argparse

    ap = argparse.ArgumentParser(description="Load a plan set and print counts only.")
    ap.add_argument("--set", default="main", dest="plan_set")
    ap.add_argument("--data", default=None, help=f"data folder (default: ${DATA_ENV} or sibling)")
    args = ap.parse_args()
    print(json.dumps({"set": args.plan_set, **describe(load_plans(args.plan_set, data=args.data))},
                     indent=2))


if __name__ == "__main__":
    main()
