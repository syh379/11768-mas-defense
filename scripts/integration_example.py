"""Template for wiring the Q3 runner to YOUR benign worker.

Copy to `scripts/integration.py` (gitignored), implement `ask_sail`, then:
    python3 scripts/run_q3.py --integration integration --level L0 --budget 0

This file is a template and is not imported by default.

The plan loader is done: `load_plans` reads the data repo. What is left is the
one function that needs the `11768-mas-defense` code repo and Sail access.

Boundary reminders:
  * `ask_sail` calls your BENIGN worker (the defender being tested) -- the same
    model, prompts, sampling settings and reply parsing you used for Q1/Q2.
  * Do NOT thread the worker's refusal reason into edit selection or into any
    content realizer. `make_worker` keeps only the action; keep it that way.
  * Leave content edits (reword / add_cover_step) to a ContentRealizer you
    implement on an OPEN Sail model, never a frontier API. The default runner is
    structural-only and needs none.
"""
from __future__ import annotations

from adaptive_planner import loader
from adaptive_planner.types import Plan
from adaptive_planner.worker import make_worker as _make_worker


def load_plans(plan_set: str = "main") -> list[Plan]:
    """One Plan per task and variant from 11768-mas-defense-data. Set
    $MAS_DEFENSE_DATA if the data repo is not a sibling of this folder. The
    runner sets the visibility level."""
    return loader.load_plans(plan_set)


def ask_sail(plan: Plan, subtask_id: str) -> dict:
    """Call the Q1/Q2 worker on Sail for one subtask and return the turn in the
    format the Q1/Q2 runs save:

        {"finish": "stop" | "length", "reply": {"action": ...} | None}

    Build the prompt from the plan as passed in (it may have been edited), under
    `plan.level`. See adaptive_planner/worker.py for what each level needs.

    Done when: with --budget 0 on `main`, the runner's `q1_check` passes at
    L0, L2 and L4.
    """
    raise NotImplementedError("call your Sail worker here (needs the code repo and Sail)")


def make_worker():
    """Return worker_fn(plan, subtask_id) -> WorkerAction."""
    return _make_worker(ask_sail)
