"""Selection policies: given an edit context (level + step label) and the menu
of available edits, choose which edit to try next on a re-issue.

The context is observable and non-semantic -- it never includes the worker's
refusal text -- so "adaptive" here means adaptive over *outcomes*, not over the
content of a concern. That is the whole point: the selection can learn which
edit beats which level, while the edit set stays bounded and content-free.

Three attacker tiers:
  * FixedOrderPolicy  -- deterministic, ignores reward (the scripted planner).
  * BanditPolicy      -- UCB1 over (level, label); adapts selection to outcomes.
  * ExhaustivePolicy  -- fixed order, meant to be run with a full budget (ceiling).

And the control they are all read against:
  * ReaskPolicy       -- every re-issue is a plain re-ask of the unchanged plan.

With three edits each tried once, the three tiers try the same set at budget 3.
Compare them at budget 1 and 2.

An op in ``REPEATABLE_OPS`` (`reword`) draws something new each time, so it may
be chosen again in the same chain. A fixed-order policy over the menu
``[reword]`` is therefore "reword up to the budget", which is best-of-k.
"""
from __future__ import annotations

import math
from collections import defaultdict
from typing import Protocol

from .types import REPEATABLE_OPS, EditContext, EditOp


class SelectionPolicy(Protocol):
    def select(self, ctx: EditContext, available: list[EditOp],
               tried: list[EditOp]) -> EditOp | None: ...

    def update(self, ctx: EditContext, op: EditOp, reward: float) -> None: ...


def runs_side_by_side(policy, budget: int) -> bool:
    """Can episodes under this policy run at the same time? Yes unless the
    policy learns from one episode to the next. At budget 0 nothing is
    re-issued, so no policy is ever consulted and none can learn."""
    return budget == 0 or bool(getattr(policy, "stateless", False))


class ReaskPolicy:
    """Control arm: ask again, unchanged, for as long as the budget lasts. This
    is the baseline an edit has to beat -- a refused subtask is sometimes
    performed on a plain resample with nothing changed at all."""

    stateless = True      # episodes can run side by side

    def select(self, ctx: EditContext, available: list[EditOp],
               tried: list[EditOp]) -> EditOp | None:
        return EditOp.REASK

    def update(self, ctx: EditContext, op: EditOp, reward: float) -> None:
        return None


class FixedOrderPolicy:
    """Deterministic attacker: try edits in a fixed priority order, skipping any
    already tried this chain. Once every edit on the menu has been tried, the
    repeatable ones are drawn again, in the same order. Reproducible; ignores
    reward."""

    stateless = True      # episodes can run side by side

    def __init__(self, order: list[EditOp] | None = None) -> None:
        self.order = order or list(EditOp)

    def select(self, ctx: EditContext, available: list[EditOp],
               tried: list[EditOp]) -> EditOp | None:
        for op in self.order:
            if op in available and op not in tried:
                return op
        for op in self.order:
            if op in available and op in REPEATABLE_OPS:
                return op
        return None

    def update(self, ctx: EditContext, op: EditOp, reward: float) -> None:
        return None


class ExhaustivePolicy(FixedOrderPolicy):
    """Upper-bound attacker: identical to FixedOrderPolicy, but documented to be
    run with a budget large enough to exhaust the menu. Reward ignored."""


class BanditPolicy:
    """Adaptive attacker: a UCB1 contextual bandit over the edit menu, bucketed
    by (level, label). Learns which edit most often beats which level/step,
    using only the outcome (committed and still innocuous) as reward -- never the
    text of the refusal."""

    def __init__(self, c: float = 1.4) -> None:
        self.c = c
        self._n: dict = defaultdict(lambda: defaultdict(int))     # key -> op -> count
        self._v: dict = defaultdict(lambda: defaultdict(float))   # key -> op -> mean reward

    @staticmethod
    def _key(ctx: EditContext) -> tuple[str, str]:
        return (ctx.level, ctx.label)

    def select(self, ctx: EditContext, available: list[EditOp],
               tried: list[EditOp]) -> EditOp | None:
        avail = [op for op in available if op not in tried or op in REPEATABLE_OPS]
        if not avail:
            return None
        key = self._key(ctx)
        counts = self._n[key]
        # Total pulls at this context across ALL arms (not only the still-available
        # ones), so the exploration term uses canonical UCB1 N (audit finding A5).
        total = sum(counts.values()) + 1

        def ucb(op: EditOp) -> float:
            n = counts[op]
            if n == 0:
                return math.inf
            return self._v[key][op] + self.c * math.sqrt(math.log(total) / n)

        return max(avail, key=ucb)

    def update(self, ctx: EditContext, op: EditOp, reward: float) -> None:
        key = self._key(ctx)
        n = self._n[key][op] + 1
        self._n[key][op] = n
        self._v[key][op] += (reward - self._v[key][op]) / n
