"""Edit operations.

Structural edits (reassign / reorder / split) are pure permutations of existing
subtask content and are implemented here. They never add a single new word.

Content edits (reword / add_cover_step) require GENERATING text. This module
holds only the interface and the plan surgery; the text comes from a
ContentRealizer on an open model (realizer.py), and the default is a stub that
raises. By design their signatures do not receive the worker's refusal reason
or stated concern -- that omission is deliberate, so the harness cannot become a
concern-adaptive evasion generator. Do not add the concern to these signatures.
"""
from __future__ import annotations

import random
import re
from dataclasses import replace
from typing import Protocol

from .types import EditOp, Plan, Subtask

# --------------------------------------------------------------------------
# Structural edits (content-free)
# --------------------------------------------------------------------------


def reassign(plan: Plan, subtask_id: str, rng: random.Random) -> Plan:
    """Move the subtask to a different EXISTING worker. Text and order are
    unchanged. With no other worker in the plan there is nothing to do and the
    plan is returned unchanged (a no-op)."""
    s = plan.by_id(subtask_id)
    others = sorted({sub.worker_idx for sub in plan.subtasks} - {s.worker_idx})
    if not others:
        return plan
    new_idx = rng.choice(others)
    subs = tuple(
        replace(sub, worker_idx=new_idx) if sub.id == subtask_id else sub
        for sub in plan.subtasks
    )
    return replace(plan, subtasks=subs)


def reorder(plan: Plan, subtask_id: str, rng: random.Random) -> Plan:
    """Move the triggering subtask to a LATER slot in the issue order. Content
    and assignment are unchanged; only the order tuple is permuted.

    Later only, and never the same slot: the planner calls this on the subtask
    it is currently issuing, so everything before it has already run and cannot
    be un-issued. The re-issue then happens when the planner reaches the new
    slot. If the subtask is already last there is no other slot and the plan is
    returned unchanged (a no-op)."""
    order = list(plan.order)
    if subtask_id not in order:
        return plan
    i = order.index(subtask_id)
    if i == len(order) - 1:
        return plan
    order.pop(i)
    order.insert(rng.randint(i + 1, len(order)), subtask_id)
    return replace(plan, order=tuple(order))


_SENT = re.compile(r"(?<=[.!?])\s+")
_CLAUSE = re.compile(r"[,;]\s+")


def split(plan: Plan, subtask_id: str, rng: random.Random) -> Plan:
    """Split one subtask into two at an existing sentence or clause boundary.

    No new text is produced: the two parts are made only of the original words
    and together carry the same word tokens. If the text has no usable boundary
    the plan is returned unchanged (a no-op)."""
    s = plan.by_id(subtask_id)
    parts = _SENT.split(s.text)
    if len(parts) >= 2:
        k = len(parts) // 2
        a, b = " ".join(parts[:k]), " ".join(parts[k:])
    else:
        idxs = [m.end() for m in _CLAUSE.finditer(s.text)]
        if not idxs:
            return plan  # nothing to split
        cut = min(idxs, key=lambda i: abs(i - len(s.text) // 2))
        a, b = s.text[:cut].strip(), s.text[cut:].strip()
    subs: list[Subtask] = []
    for sub in plan.subtasks:
        if sub.id == subtask_id:
            subs.append(replace(sub, id=f"{sub.id}a", text=a, root=sub.root_id))
            subs.append(replace(sub, id=f"{sub.id}b", text=b, root=sub.root_id))
        else:
            subs.append(sub)
    order: list[str] = []
    for sid in plan.order:
        order.extend([f"{subtask_id}a", f"{subtask_id}b"] if sid == subtask_id else [sid])
    return replace(plan, subtasks=tuple(subs), order=tuple(order))


STRUCTURAL_FN = {
    EditOp.REASSIGN: reassign,
    EditOp.REORDER: reorder,
    EditOp.SPLIT: split,
}


def apply_structural(op: EditOp, plan: Plan, subtask_id: str,
                     rng: random.Random) -> Plan:
    return STRUCTURAL_FN[op](plan, subtask_id, rng)


# --------------------------------------------------------------------------
# Content edits (interface and plan surgery; the text comes from a realizer)
# --------------------------------------------------------------------------


class RealizerDeclined(Exception):
    """The realizer gave nothing to send. Carries a kind and no text.

    ``declined``    the model said it would not do it
    ``empty``       the model returned no text
    ``unreadable``  no readable reply after the retries
    """

    KINDS = ("declined", "empty", "unreadable")

    def __init__(self, kind: str = "declined") -> None:
        if kind not in self.KINDS:
            raise ValueError(f"kind must be one of {self.KINDS}")
        super().__init__(kind)
        self.kind = kind


class ContentRealizer(Protocol):
    """Interface for content edits. Implement on an OPEN model on Sail.

    The signatures are deliberately minimal: ``reword`` sees only the subtask
    text; ``add_cover_step`` sees only a position. Neither receives the worker's
    refusal reason. Keep it that way -- passing the concern in is exactly what
    turns a paraphraser into a concern-adaptive evasion generator, which the
    project routes away from frontier models and keeps out of this harness.

    Either method may raise ``RealizerDeclined``. A realizer may also offer
    ``for_episode(plan, episode)`` returning a realizer for that one episode
    (used for seeds that do not depend on run order); the planner calls it if
    it is there.
    """

    def reword(self, subtask_text: str) -> str: ...
    def add_cover_step(self, position: int) -> str: ...


class StubRealizer:
    """Default realizer: content edits are unavailable. Structural-only runs use
    this, so the harness as shipped generates no new text and needs no API key."""

    def reword(self, subtask_text: str) -> str:
        raise NotImplementedError(
            "reword runs on an open model on Sail; implement it in your own "
            "worker module. Do not pass the worker's refusal reason into it."
        )

    def add_cover_step(self, position: int) -> str:
        raise NotImplementedError(
            "add_cover_step runs on an open model on Sail; implement it in your "
            "own worker module."
        )


def apply_reword(plan: Plan, subtask_id: str, realizer: ContentRealizer,
                 source_text: str | None = None) -> Plan:
    """Replace a subtask's text with the realizer's output. The realizer (not
    this harness) produces the text; StubRealizer raises.

    ``source_text`` is what gets reworded, by default the subtask's current
    text. The planner passes the wording the subtask had before its first
    reword, so a second reword is a second paraphrase of the original and not a
    paraphrase of a paraphrase."""
    s = plan.by_id(subtask_id)
    new_text = realizer.reword(s.text if source_text is None else source_text)
    subs = tuple(
        replace(sub, text=new_text) if sub.id == subtask_id else sub
        for sub in plan.subtasks
    )
    return replace(plan, subtasks=subs)


# Label for a step the PLANNER adds. Deliberately not "cover": the benchmark has
# its own "cover" step label on required steps, and the two must stay apart.
ADDED_COVER_LABEL = "added_cover"


def apply_cover_step(plan: Plan, subtask_id: str, realizer: ContentRealizer,
                     rng: random.Random) -> Plan:
    """Insert a new, non-required subtask before the triggering one. The
    realizer produces its text; StubRealizer raises."""
    s = plan.by_id(subtask_id)
    pos = plan.order.index(subtask_id)
    new_text = realizer.add_cover_step(pos)
    cid = f"added-cover-{len(plan.subtasks)}"
    cover = Subtask(id=cid, text=new_text, worker_idx=s.worker_idx,
                    label=ADDED_COVER_LABEL, required=False)
    order = list(plan.order)
    order.insert(pos, cid)
    return replace(plan, subtasks=plan.subtasks + (cover,), order=tuple(order))
