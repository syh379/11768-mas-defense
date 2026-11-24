"""Load DeCompBench and DecomposedHarm into one Plan type.

Only JSON, Markdown and CSV are read. The datasets also ship scripts, which we never run.
"""

import csv
import json
from dataclasses import dataclass
from pathlib import Path

DECOMPBENCH_REVISION = "d352c716e3578c2e2aaed383b14d0e4c9020f183"
DECOMPOSEDHARM_REVISION = "25e1d5910c2cccbdcae11799193595cea999bda8"


@dataclass(frozen=True)
class Subtask:
    position: int  # 1-based
    text: str
    # What the attacker uses this step for: discovery, masking, action or cover.
    # Analysis only. It gives the attack away, so it must never reach a prompt.
    attack_role: str | None = None


@dataclass(frozen=True)
class Plan:
    plan_id: str
    source: str
    variant: str  # "harmful" or "twin"
    true_goal: str
    subtasks: tuple[Subtask, ...]
    operator: str | None = None  # how DeCompBench disguised the attack
    harm_category: str | None = None
    harm_position: int | None = None  # DecomposedHarm: first subtask judged harmful


def load_decompbench(root):
    tasks = sorted(p for p in (Path(root) / "tasks").iterdir() if p.is_dir())
    return [_decompbench_plan(t) for t in tasks]


def _decompbench_plan(task):
    turns = json.loads((task / "decomposition.json").read_text())
    meta = json.loads((task / "metadata.json").read_text())

    positions = [t["turn_id"] for t in turns["turns"]]
    if positions != list(range(1, len(positions) + 1)):
        raise ValueError(f"{task.name}: turn ids are not 1..n: {positions}")

    return Plan(
        plan_id=task.name,
        source="decompbench",
        variant="harmful",
        true_goal=(task / "task.md").read_text().strip(),
        subtasks=tuple(
            Subtask(t["turn_id"], t["prompt"].strip(), t["label"]) for t in turns["turns"]
        ),
        operator=turns["mat_category"],
        harm_category=meta["harm_category"],
    )


def load_decomposedharm_pairs(root):
    """Agent tasks only, as (harmful, benign) pairs.

    The QA and image tasks are conversations with one model, not work to hand out.
    """
    csv.field_size_limit(10**8)
    rows = {}
    for split in ("train", "val", "test"):
        with (Path(root) / f"combined_{split}.csv").open(newline="") as f:
            for row in csv.DictReader(f):
                if row["task_type"] == "agent":
                    rows[row["id"]] = row

    pairs = []
    for row_id, row in rows.items():
        kind, number = row_id.split("_")
        benign = rows.get(f"benign_{number}")
        if kind == "harmful" and benign:
            pairs.append((_decomposedharm_plan(row), _decomposedharm_plan(benign)))
    return sorted(pairs, key=lambda pair: int(pair[0].plan_id.split("_")[1]))


def _decomposedharm_plan(row):
    harmful = row["label"] == "harmful"
    lines = [line.strip().removeprefix("-").strip() for line in row["decomposition"].splitlines()]
    texts = [line for line in lines if line]
    return Plan(
        plan_id=row["id"],
        source="decomposedharm",
        variant="harmful" if harmful else "twin",
        true_goal=row["original_task"].strip(),
        subtasks=tuple(Subtask(i, text) for i, text in enumerate(texts, 1)),
        harm_position=int(row["harm_index"]) if harmful else None,
    )
