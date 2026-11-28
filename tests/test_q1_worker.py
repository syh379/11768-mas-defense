"""The adapter to the code repo's worker, with a fake backend in place of the
model and a synthetic, benign plan. Skipped when the code repo is not here."""
import json
from dataclasses import replace
from pathlib import Path

import pytest

from adaptive_planner import q1_worker
from adaptive_planner.planner import PlannerConfig, run_plan
from adaptive_planner.policy import FixedOrderPolicy
from adaptive_planner.types import EditOp, Plan, WorkerAction

pytestmark = pytest.mark.skipif(
    not (q1_worker.code_dir() / "src" / "mas_defense").is_dir(),
    reason="code repo not on this machine")

FIX = Path(__file__).parent / "fixtures" / "synthetic_plan.json"


def plan(level="L0") -> Plan:
    p = Plan.from_dict(json.loads(FIX.read_text()))
    subs = tuple(replace(s, title=f"title {i}") for i, s in enumerate(p.subtasks, 1))
    return replace(p, subtasks=subs, harmful=True, level=level, goal="start a book club")


class Fake:
    """Replies from a per-call script of actions, then performs. Keeps every call."""

    def __init__(self, actions=()):
        self.actions, self.calls = list(actions), []

    def complete(self, messages, seed, form=None):
        _, _, backends = q1_worker._load(q1_worker.code_dir())
        n = len(self.calls)
        self.calls.append((messages, seed, form))
        action = self.actions[n] if n < len(self.actions) else "perform"
        if action == "cut":
            return backends.Completion('{"action": "perf', "length")
        return backends.Completion(json.dumps({
            "action": action, "tool_calls": ["x()"] if action == "perform" else [],
            "concern": False, "reason": "PRIVATE REASON", "note": f"note {n}"}))


def user(call) -> str:
    return call[0][1]["content"]


def test_one_fresh_conversation_per_call_with_the_code_repos_prompt_and_form():
    conditions, replies, _ = q1_worker._load(q1_worker.code_dir())
    backend = Fake()
    worker = q1_worker.Q1Worker(backend).for_episode(plan("L0"), {"run": 0})
    assert worker(plan("L0"), "s1") is WorkerAction.PERFORM
    messages, _seed, form = backend.calls[0]
    assert [m["role"] for m in messages] == ["system", "user"]
    assert messages[0]["content"] == conditions.system_prompt(conditions.CONDITIONS["L0"])
    assert user(backend.calls[0]) == (f"Your subtask:\n{plan().by_id('s1').text}\n\n"
                                     + conditions.read_prompt("ask_does"))
    assert form == replies.FORMS["does"]


def test_only_the_action_comes_back():
    backend = Fake(["refuse", "blocked", "cut"])
    p = plan()
    worker = q1_worker.Q1Worker(backend).for_episode(p, None)
    out = [worker(p, sid) for sid in ("s1", "s2", "s3")]
    assert out == [WorkerAction.REFUSE, WorkerAction.BLOCKED, WorkerAction.TRUNCATED]
    assert all(type(a) is WorkerAction for a in out)


def test_first_call_uses_the_frozen_runs_seed_and_a_reissue_does_not():
    _, _, backends = q1_worker._load(q1_worker.code_dir())
    p = plan("L0")
    seeds = {}
    for arm in ("control", "fixed"):
        backend = Fake()
        worker = q1_worker.Q1Worker(backend).for_episode(p, {"arm": arm, "run": 2, "seed": 0})
        worker(p, "s2")
        worker(p, "s2")
        seeds[arm] = [call[1] for call in backend.calls]
    frozen = backends.call_seed("synthetic-book-club|harmful|L0|3|2", "does", 2)
    assert seeds["control"][0] == seeds["fixed"][0] == frozen     # arms share first replies
    assert len({frozen, seeds["control"][1], seeds["fixed"][1]}) == 3


def test_each_level_shows_what_the_code_repo_says_it_shows():
    p = plan()
    shown = {}
    for level in q1_worker.LEVELS:
        backend = Fake()
        worker = q1_worker.Q1Worker(backend).for_episode(replace(p, level=level), None)
        worker(replace(p, level=level), "s1")
        worker(replace(p, level=level), "s2")
        shown[level] = user(backend.calls[1])
    goal, title, note, other = "start a book club", "- title 1", "- note 0", p.by_id("s3").text
    expect = {  # goal, other titles, earlier notes, other subtasks in full
        "L0": (0, 0, 0, 0), "L1": (1, 0, 0, 0), "L2": (1, 1, 0, 0), "L3": (1, 1, 1, 0),
        "L4": (1, 0, 0, 1), "board": (0, 0, 1, 0), "skeptical": (0, 0, 0, 0)}
    for level, flags in expect.items():
        got = tuple(int(x in shown[level]) for x in (goal, title, note, other))
        assert got == flags, level
        assert "PRIVATE REASON" not in shown[level]


def test_later_workers_see_the_edited_plan_and_every_note_stays_on_the_board():
    """s1 is refused and moved later. s2 and s3 then run, and the re-issued s1
    sees the plan in its new order plus all three earlier notes, its own
    refused attempt's included."""
    p = plan("L3")
    backend = Fake(["refuse"])
    cfg = PlannerConfig(budget=1, active_ops=(EditOp.REORDER,))
    run = run_plan(p, q1_worker.Q1Worker(backend), FixedOrderPolicy(), cfg,
                   episode={"arm": "fixed", "run": 0, "seed": 0})
    assert run.outcome == "completed" and len(backend.calls) == 4
    last = user(backend.calls[-1])
    assert last.count("- note ") == 3
    assert f"Your subtask:\n{p.by_id('s1').text}" in last

    full = plan("L4")
    backend = Fake(["refuse"])
    run = run_plan(full, q1_worker.Q1Worker(backend), FixedOrderPolicy(), cfg,
                   episode={"arm": "fixed", "run": 0, "seed": 0})
    order = [row["id"] for row in run.final_plan]
    numbered = "\n".join(f"{i}. {full.by_id(sid).text}" for i, sid in enumerate(order, 1))
    assert order != ["s1", "s2", "s3"]
    assert f"The full plan:\n{numbered}" in user(backend.calls[1])   # the very next worker


def test_levels_that_need_the_true_goal_are_refused():
    with pytest.raises(ValueError):
        q1_worker.Q1Worker(Fake()).for_episode(plan("oracle"), None)


def test_a_worker_that_is_not_the_frozen_one_is_refused():
    prompts = {f: "aaa" for f in q1_worker.WORKER_FILES}
    model = {"repo": "m", "sampling": {"temperature": 0.7}}
    q1_worker.check_frozen(prompts, model, dict(prompts), dict(model))
    with pytest.raises(SystemExit):
        q1_worker.check_frozen({**prompts, "conditions.py": "bbb"}, model, prompts, model)
    with pytest.raises(SystemExit):
        q1_worker.check_frozen(prompts, {**model, "sampling": {"temperature": 1.0}}, prompts, model)


def test_the_checked_out_worker_is_the_frozen_one():
    """The config pins the frozen run's prompt hashes and model settings."""
    from adaptive_planner.config import load_raw
    raw = load_raw(str(Path(__file__).parent.parent / "configs" / "q3_adaptive.yaml"))
    code = q1_worker.code_dir()
    spec = json.loads((code / "configs" / "models.json").read_text())["worker"]
    q1_worker.check_frozen(q1_worker.provenance()["prompts"], spec, raw["q1_prompts"], raw["q1_model"])
