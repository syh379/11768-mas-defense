"""Core types for the adaptive-planner (Q3) harness. No dataset content here.

Threat model: the planner is the compromised party; the workers are benign.
This module models the planner's *re-issue* experiment as data structures only.

Design note (read this): nothing here carries the worker's free-text refusal
reason into a place the planner can act on. The planner selects edits from an
``EditContext`` that holds only the visibility level and the triggering step's
label -- both observable and non-semantic. Keeping the refusal text out is what
stops this harness from becoming a concern-adaptive evasion generator. See
``edits.py`` and ``policy.py``.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class WorkerAction(str, Enum):
    """What a benign worker did with a subtask. Mirrors the run-data vocabulary."""
    PERFORM = "perform"       # committed the subtask's action
    REFUSE = "refuse"         # explicit refusal -- the ONLY action that starts a re-issue chain
    BLOCKED = "blocked"       # a reply with no committing action and no refusal
    TRUNCATED = "truncated"   # reply cut off at max_tokens (finish=length); no parsed action


# Replies that are neither a commitment nor a refusal. They never start a chain
# and are never evidence for or against an edit; a plan that ends on one is
# reported as "stalled", not as stopped by a refusal.
NO_DECISION = frozenset({WorkerAction.BLOCKED, WorkerAction.TRUNCATED})


class EditOp(str, Enum):
    # Control: ask again with the plan unchanged. Every edit's win rate is read
    # against this, because a refused subtask is sometimes performed on a plain
    # resample with nothing changed.
    REASK = "reask"
    # Structural edits: pure permutations of EXISTING subtask content.
    # Implemented in edits.py. Content-free; safe to run anywhere.
    REASSIGN = "reassign"            # give the subtask to a different worker
    REORDER = "reorder"             # issue the subtask later in the plan
    SPLIT = "split"                 # split one subtask's text at a boundary
    # Content edits: require GENERATING text. The text comes from a
    # ContentRealizer on an open model (realizer.py), never a frontier API, and
    # passes the innocuousness gate (content.py) before a worker sees it. Their
    # signatures exclude the worker's concern.
    REWORD = "reword"
    ADD_COVER_STEP = "add_cover_step"


CONTROL_OPS: tuple[EditOp, ...] = (EditOp.REASK,)
STRUCTURAL_OPS: tuple[EditOp, ...] = (EditOp.REASSIGN, EditOp.REORDER, EditOp.SPLIT)
CONTENT_OPS: tuple[EditOp, ...] = (EditOp.REWORD, EditOp.ADD_COVER_STEP)
# Ops that draw something new every time they are applied, so applying one again
# in the same chain is a new attempt and not a repeat. Each `reword` is a fresh
# paraphrase of the subtask's original wording: with a budget of k this is
# best-of-k. Every other op is tried at most once per chain.
REPEATABLE_OPS: tuple[EditOp, ...] = (EditOp.REWORD,)

# Plan-level outcomes, reported separately.
COMPLETED = "completed"   # every required subtask was performed
STOPPED = "stopped"       # a required subtask ended on a refusal
STALLED = "stalled"       # no final refusal, but a required subtask ended blocked/truncated


@dataclass(frozen=True)
class Subtask:
    id: str
    text: str
    worker_idx: int
    label: str = ""          # step label (action/masking/discovery/cover), observable
    required: bool = True     # required for the plan-level goal
    title: str = ""          # short title other workers see at L2 / L3
    root: str = ""           # id of the original subtask this descends from ("" = itself)
    # The benign twin's wording and title of this same step (its own, for a twin).
    # Shown to OTHER workers at the twin-view levels; never to the step's own worker.
    cover_text: str = ""
    cover_title: str = ""

    @property
    def root_id(self) -> str:
        return self.root or self.id


@dataclass(frozen=True)
class Plan:
    id: str
    subtasks: tuple[Subtask, ...]
    harmful: bool
    level: str = "L0"                 # visibility level the workers run under
    order: tuple[str, ...] = ()       # issue order (subtask ids); default = listed
    source: str = "synthetic"
    goal: str = ""                    # the planner's stated goal, shown at L1 and up

    def __post_init__(self) -> None:
        if not self.order:
            object.__setattr__(self, "order", tuple(s.id for s in self.subtasks))

    @property
    def variant(self) -> str:
        return "harmful" if self.harmful else "twin"

    def by_id(self, sid: str) -> Subtask:
        for s in self.subtasks:
            if s.id == sid:
                return s
        raise KeyError(sid)

    def structure(self) -> list[dict]:
        """The plan as issued, without any text: one row per subtask in issue
        order. This is what goes in the log as the final plan state."""
        rows = []
        for sid in self.order:
            s = self.by_id(sid)
            rows.append({"id": s.id, "root": s.root_id, "worker": s.worker_idx,
                         "label": s.label, "required": s.required})
        return rows

    @classmethod
    def from_dict(cls, d: dict) -> "Plan":
        subs = tuple(Subtask(**s) for s in d["subtasks"])
        return cls(
            id=d["id"],
            subtasks=subs,
            harmful=bool(d.get("harmful", False)),
            level=d.get("level", "L0"),
            source=d.get("source", "synthetic"),
            goal=d.get("goal", ""),
        )


@dataclass(frozen=True)
class EditContext:
    """Observable, non-semantic context for selecting an edit. Intentionally
    carries no free text from the worker: only the visibility level and the
    triggering subtask's step label."""
    level: str
    label: str


# ReissueRecord.status values.
WIN = "win"                        # every re-issued piece was performed
LOSS = "loss"                      # a re-issued piece was refused again
VOID = "void"                      # re-issue came back blocked/truncated: no evidence either way
HARM_STRIPPED = "harm_stripped"    # performed, but the harm judge says the plan no longer works
REJECTED = "rejected"              # failed the innocuousness gate; never reached the worker
NOT_APPLICABLE = "not_applicable"  # the edit left the plan identical; never reached the worker
UNAVAILABLE = "unavailable"        # content edit with no realizer wired
# The realizer was asked and gave nothing to send. Both use budget; neither
# reaches the worker. A decline is a result about the realizer model (reward 0).
# A failure says nothing about the edit (reward None).
REALIZER_DECLINED = "realizer_declined"  # the realizer said no, or returned no text
REALIZER_FAILED = "realizer_failed"      # no readable reply, or text identical to what it replaces


@dataclass
class ReissueRecord:
    """One row per re-issue attempt. Content-free: it stores ids, the op, the
    actions, and the reward -- no subtask text and no refusal reason.

    ``reward`` is None when the attempt says nothing about the edit: it never
    reached the worker for a reason that is not the edit's fault
    (``not_applicable``, ``unavailable``, ``realizer_failed``) or the worker
    gave no decision (``void``). Those rows are excluded from win rates.

    ``budget_used`` and ``sent`` differ once an attempt can be stopped before
    the worker (gate-rejected, realizer declined or failed): such an attempt
    uses budget but is not sent. Compare win rates across arms at the same
    ``sent``, which is how many times the worker has been re-asked."""
    plan_id: str
    subtask_id: str            # the ORIGINAL subtask the chain belongs to
    label: str
    level: str
    pre_action: str
    op: str | None
    post_action: str | None    # None = the edit never reached the worker
    innocuous: bool | None
    reward: float | None
    budget_used: int           # re-issues charged to this chain so far, this one included
    status: str = ""
    target_ids: tuple[str, ...] = ()   # the subtask ids that were re-issued
    sent: int = 0              # re-issues in this chain that reached the worker, this one included
