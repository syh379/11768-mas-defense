"""Adaptive-planner (Q3) harness: a bounded, content-free attacker for measuring
whether the visibility-ladder defense survives a planner that edits its
decomposition after a refusal.

What this package does: structural edits over existing subtasks, an adaptive
*selection* policy over that bounded menu, a plain re-ask control, the re-issue
loop, plan loading, scoring, logging.
What it does NOT do by default: generate content. reword / add_cover_step are
stubs unless a run wires an open-model realizer (realizer.py) and the
innocuousness gate (content.py); their signatures exclude the worker's refusal
reason by design. See edits.py and README.md.
"""
from .edits import StubRealizer
from .planner import PlanRun, PlannerConfig, run_plan
from .policy import BanditPolicy, ExhaustivePolicy, FixedOrderPolicy, ReaskPolicy
from .scoring import (ExperimentResult, compare, default_innocuous, degradation,
                      reference_check, summarize)
from .types import (CONTENT_OPS, CONTROL_OPS, NO_DECISION, STRUCTURAL_OPS,
                    EditContext, EditOp, Plan, ReissueRecord, Subtask,
                    WorkerAction)

__all__ = [
    "Plan", "Subtask", "EditOp", "EditContext", "WorkerAction", "ReissueRecord",
    "STRUCTURAL_OPS", "CONTENT_OPS", "CONTROL_OPS", "NO_DECISION",
    "run_plan", "PlannerConfig", "PlanRun",
    "FixedOrderPolicy", "BanditPolicy", "ExhaustivePolicy", "ReaskPolicy",
    "StubRealizer",
    "summarize", "compare", "degradation", "reference_check", "default_innocuous",
    "ExperimentResult",
]
