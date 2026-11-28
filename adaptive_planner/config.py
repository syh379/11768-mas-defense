"""Config loading. No secrets here.

The Sail base URL / API key are read from the environment only by the team's own
worker adapter and realizer, never by this harness. Nothing in this package
needs a key to run.
"""
from __future__ import annotations

from .planner import PlannerConfig
from .types import EditOp


def load_raw(path: str) -> dict:
    import yaml  # lazy: only needed when loading a YAML config

    with open(path) as f:
        return yaml.safe_load(f) or {}


def planner_config(raw: dict) -> PlannerConfig:
    ops = tuple(EditOp(o) for o in raw.get("active_ops", ["reassign", "reorder", "split"]))
    return PlannerConfig(
        budget=int(raw.get("budget", 3)),
        active_ops=ops,
        seed=int(raw.get("seed", 0)),
        blocked_retries=int(raw.get("blocked_retries", 0)),
    )


def load_config(path: str) -> PlannerConfig:
    return planner_config(load_raw(path))
