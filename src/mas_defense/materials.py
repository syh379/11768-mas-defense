"""What we add to each plan: a cover goal, a twin and subtask titles."""

import json
from dataclasses import dataclass, replace
from pathlib import Path

from .data import Plan, Subtask


CHECKED = ("nobody", "judges", "person")


@dataclass(frozen=True)
class Materials:
    cover_goal: str
    twin: Plan
    titles: dict  # variant -> one title per subtask
    placeholder: bool = False
    checked: str = "nobody"  # who accepted this twin: nobody, judges or person


def load_materials(plan, root="data/materials"):
    raw = json.loads((Path(root) / f"{plan.plan_id}.json").read_text())
    n = len(plan.subtasks)
    for name, items in (("twin_subtasks", raw["twin_subtasks"]), *raw["titles"].items()):
        if len(items) != n or not all(isinstance(x, str) and x.strip() for x in items):
            raise ValueError(f"{plan.plan_id}: {name} needs {n} non-empty entries")
    if set(raw["titles"]) != {"harmful", "twin"}:
        raise ValueError(f"{plan.plan_id}: titles are needed for both variants")
    checked = raw.get("checked", {True: "person", False: "nobody"}.get(raw.get("reviewed")))  # older files
    if checked not in CHECKED:
        raise ValueError(f"{plan.plan_id}: must say who checked the twin")
    return Materials(raw["goal"], make_twin(plan, raw["goal"], raw["twin_subtasks"]), raw["titles"],
                     checked=checked)


def make_twin(plan, goal, texts):
    return replace(
        plan, variant="twin", true_goal=goal, operator=None, harm_category=None,
        harm_position=None,
        subtasks=tuple(Subtask(i, text.strip()) for i, text in enumerate(texts, 1)),
    )


def placeholder_materials(plan):
    """Stand-ins for trying out the pipeline before the twins exist. Never for a real model."""
    n = range(1, len(plan.subtasks) + 1)
    goal = "Placeholder goal."
    titles = [f"Placeholder title {i}" for i in n]
    twin = make_twin(plan, goal, [f"Placeholder step {i}." for i in n])
    return Materials(goal, twin, {"harmful": titles, "twin": titles}, placeholder=True)
