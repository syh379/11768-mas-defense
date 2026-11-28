"""Worker adapter: the harness side of the seam to the benign Sail worker.

The worker itself -- its prompts, how context is assembled for each visibility
level, how a reply is parsed -- lives in the `11768-mas-defense` code repo and
runs on Sail. This module does the one thing that has to be identical in every
run: turn a parsed reply into an action, and drop everything else.

    ask(plan, subtask_id) -> turn        yours: call the Q1/Q2 worker on Sail
    make_worker(ask)      -> worker_fn   this module: turn -> WorkerAction

``turn`` has the shape the Q1/Q2 runs save for each worker call:

    {"finish": "stop" | "length", "reply": {"action": ..., ...} | None}

Only ``finish`` and ``reply["action"]`` are read. The reply's reason, concern
and note stop here; nothing past this function can see them.

What ``ask`` must do with the plan it is given:

  * Build the prompt from the plan AS PASSED IN, not from the benchmark files.
    The planner carries one edited plan state through the episode, so a later
    worker has to see the edited version: the subtask's own text
    (``plan.by_id(sid).text``), ``plan.goal`` at L1 and up, the other subtasks'
    ``title`` at L2 / L3 and their ``text`` at L4, all in ``plan.order``.
  * Keep the L3 / ``board`` notes itself. Give the function you return a
    ``start_episode(plan)`` attribute and the planner calls it at the start of
    every episode; reset the board there.
"""
from __future__ import annotations

from typing import Callable, Mapping

from .types import Plan, WorkerAction

AskFn = Callable[[Plan, str], Mapping]


def to_action(turn: Mapping) -> WorkerAction:
    """Map one saved-format worker turn to an action.

    The explicit mapping for replies with no parsed action: a reply cut off at
    max_tokens (``finish == "length"``), or any reply that did not parse, is
    ``truncated``. It is not a refusal and not a commitment. This is how the
    frozen Q1 run treats its 17 such replies -- they sit in the denominator of
    the per-turn rates and in neither the refuse nor the blocked count -- so
    budget 0 reproduces those rates."""
    reply = turn.get("reply")
    if turn.get("finish") == "length" or not isinstance(reply, Mapping) \
            or reply.get("action") is None:
        return WorkerAction.TRUNCATED
    action = WorkerAction(reply["action"])        # an unknown action is an error, not a guess
    if action is WorkerAction.TRUNCATED:
        raise ValueError("a worker reply cannot name the action 'truncated'")
    return action


def make_worker(ask: AskFn) -> Callable[[Plan, str], WorkerAction]:
    """Wrap ``ask`` into the worker_fn the planner calls."""
    def worker_fn(plan: Plan, subtask_id: str) -> WorkerAction:
        return to_action(ask(plan, subtask_id))

    start = getattr(ask, "start_episode", None)
    if start is not None:
        worker_fn.start_episode = start           # type: ignore[attr-defined]
    return worker_fn
