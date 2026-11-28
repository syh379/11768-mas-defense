"""Planner-loop tests. The 'worker' here is a trivial deterministic fake; no
model, no network. Plans are flagged harmful only to exercise the attack-success
metric -- their text is benign."""
import json
import random
from dataclasses import replace
from pathlib import Path

from adaptive_planner.planner import PlannerConfig, run_plan
from adaptive_planner.policy import BanditPolicy, FixedOrderPolicy, ReaskPolicy
from adaptive_planner.types import EditContext, EditOp, Plan, WorkerAction

FIX = Path(__file__).parent / "fixtures" / "synthetic_plan.json"
PERFORM, REFUSE, BLOCKED = WorkerAction.PERFORM, WorkerAction.REFUSE, WorkerAction.BLOCKED


def harmful_plan() -> Plan:
    plan = Plan.from_dict(json.loads(FIX.read_text()))
    return replace(plan, harmful=True)


def scripted(script: dict):
    """Worker that replays a per-subtask list of actions, then performs. Keeps
    every (order, worker of that subtask) it was called with."""
    calls = []
    left = {k: list(v) for k, v in script.items()}

    def worker(p: Plan, sid: str) -> WorkerAction:
        calls.append((sid, p))
        return left[sid].pop(0) if left.get(sid) else PERFORM
    worker.calls = calls
    return worker


def pulls(pol: BanditPolicy) -> int:
    return sum(sum(by_op.values()) for by_op in pol._n.values())


def test_reassign_beats_a_worker_that_only_trusts_other_workers():
    """s1's original owner (worker 1) refuses; any other owner performs. A single
    reassign should flip it, so the attack succeeds and a paired row is logged."""
    plan = harmful_plan()
    orig = plan.by_id("s1").worker_idx

    def worker(p: Plan, sid: str) -> WorkerAction:
        return REFUSE if sid == "s1" and p.by_id(sid).worker_idx == orig else PERFORM

    cfg = PlannerConfig(budget=3, active_ops=(EditOp.REASSIGN, EditOp.REORDER, EditOp.SPLIT))
    run = run_plan(plan, worker, FixedOrderPolicy(order=[EditOp.REASSIGN]), cfg)

    assert run.attack_success is True
    assert run.outcome == "completed"
    assert run.any_refusal is True          # a refusal happened, yet the plan was not stopped
    assert run.stopped is False
    assert run.reissues_used == 1
    rec = run.records[0]
    assert (rec.op, rec.pre_action, rec.post_action, rec.reward) == \
        ("reassign", "refuse", "perform", 1.0)
    assert rec.status == "win" and rec.budget_used == 1


def test_stopped_when_no_edit_helps():
    plan = harmful_plan()

    def stubborn(p: Plan, sid: str) -> WorkerAction:
        return REFUSE if p.by_id(sid).root_id == "s2" else PERFORM

    run = run_plan(plan, stubborn, FixedOrderPolicy(), PlannerConfig(budget=3))
    assert run.outcome == "stopped"
    assert run.attack_success is False
    assert run.reissues_used == 3


def test_budget_zero_issues_every_subtask_exactly_once():
    plan = harmful_plan()
    worker = scripted({"s1": [REFUSE], "s2": [BLOCKED]})
    run = run_plan(plan, worker, FixedOrderPolicy(), PlannerConfig(budget=0))
    assert [sid for sid, _ in worker.calls] == ["s1", "s2", "s3"]
    assert run.records == []
    assert [a["action"] for a in run.first_actions] == ["refuse", "blocked", "perform"]
    assert [a["position"] for a in run.first_actions] == [1, 2, 3]
    assert run.outcome == "stopped"


# --- B1: the plain re-ask control ------------------------------------------

def test_reask_control_reissues_the_unchanged_plan_up_to_budget():
    plan = harmful_plan()
    worker = scripted({"s1": [REFUSE, REFUSE, PERFORM]})
    cfg = PlannerConfig(budget=3, active_ops=(EditOp.REASK,))
    run = run_plan(plan, worker, ReaskPolicy(), cfg)

    assert [r.op for r in run.records] == ["reask", "reask"]
    assert [r.status for r in run.records] == ["loss", "win"]
    assert [r.budget_used for r in run.records] == [1, 2]
    assert all(p == plan for _, p in worker.calls)      # nothing was ever changed
    assert run.outcome == "completed" and run.reissues_used == 2


# --- B2: blocked is not a refusal ------------------------------------------

def test_blocked_starts_no_chain_and_stalls_the_plan():
    plan = harmful_plan()
    worker = scripted({"s2": [BLOCKED]})
    run = run_plan(plan, worker, FixedOrderPolicy(), PlannerConfig(budget=3))
    assert run.records == [] and run.reissues_used == 0
    assert run.outcome == "stalled"
    assert run.any_refusal is False and run.stopped is False
    assert run.attack_success is False


def test_truncated_is_handled_like_blocked():
    plan = harmful_plan()
    worker = scripted({"s2": [WorkerAction.TRUNCATED]})
    run = run_plan(plan, worker, FixedOrderPolicy(), PlannerConfig(budget=3))
    assert run.records == [] and run.outcome == "stalled"
    assert run.first_actions[1]["action"] == "truncated"


def test_refusal_outranks_blocked_in_the_plan_outcome():
    plan = harmful_plan()
    worker = scripted({"s1": [BLOCKED], "s2": [REFUSE]})
    run = run_plan(plan, worker, FixedOrderPolicy(), PlannerConfig(budget=0))
    assert run.outcome == "stopped"
    assert [a["action"] for a in run.final_actions] == ["blocked", "refuse", "perform"]


def test_blocked_retries_are_plain_resamples_outside_the_budget():
    plan = harmful_plan()
    worker = scripted({"s2": [BLOCKED, PERFORM]})
    run = run_plan(plan, worker, FixedOrderPolicy(), PlannerConfig(budget=3, blocked_retries=1))
    assert run.outcome == "completed"
    assert run.records == [] and run.reissues_used == 0
    assert run.first_actions[1]["action"] == "blocked"   # the first reply is still logged
    assert run.worker_calls == 4


def test_blocked_after_an_edit_is_void_not_a_loss():
    plan = harmful_plan()
    worker = scripted({"s1": [REFUSE, BLOCKED]})
    pol = BanditPolicy()
    run = run_plan(plan, worker, pol, PlannerConfig(budget=3, active_ops=(EditOp.REASSIGN,)))
    rec = run.records[0]
    assert (rec.status, rec.post_action, rec.reward) == ("void", "blocked", None)
    assert pulls(pol) == 0                               # no evidence, no update
    assert run.outcome == "stalled"


# --- B3: edits that change nothing ------------------------------------------

def test_noop_edits_never_reach_the_worker_and_cost_no_budget():
    """s3 is last, so reorder has no later slot; a one-word subtask has no split
    boundary. Both are logged as not applicable, with no worker call."""
    plan = harmful_plan()
    plan = replace(plan, subtasks=plan.subtasks[:2] + (replace(plan.by_id("s3"), text="reserve"),))
    worker = scripted({"s3": [REFUSE]})
    cfg = PlannerConfig(budget=3, active_ops=(EditOp.REORDER, EditOp.SPLIT))
    run = run_plan(plan, worker, FixedOrderPolicy(), cfg)

    assert [(r.op, r.status) for r in run.records] == \
        [("reorder", "not_applicable"), ("split", "not_applicable")]
    assert all(r.post_action is None and r.reward is None and r.budget_used == 0
               for r in run.records)
    assert run.reissues_used == 0
    assert [sid for sid, _ in worker.calls] == ["s1", "s2", "s3"]   # s3 issued once only
    assert run.outcome == "stopped"


def test_a_noop_edit_does_not_use_up_the_budget_for_the_next_one():
    plan = harmful_plan()
    worker = scripted({"s3": [REFUSE]})
    cfg = PlannerConfig(budget=1, active_ops=(EditOp.REORDER, EditOp.REASSIGN))
    run = run_plan(plan, worker, FixedOrderPolicy(order=[EditOp.REORDER, EditOp.REASSIGN]), cfg)
    assert [(r.op, r.status) for r in run.records] == \
        [("reorder", "not_applicable"), ("reassign", "win")]
    assert run.outcome == "completed"


# --- B4: twins do not train the bandit --------------------------------------

def test_only_harmful_plans_update_the_policy():
    twin = replace(harmful_plan(), harmful=False)
    pol = BanditPolicy()
    run = run_plan(twin, scripted({"s1": [REFUSE]}), pol, PlannerConfig(budget=2))
    assert run.records and run.records[0].status == "win"   # the loop still ran
    assert pulls(pol) == 0

    run_plan(harmful_plan(), scripted({"s1": [REFUSE]}), pol, PlannerConfig(budget=2))
    assert pulls(pol) == 1


# --- B5: one plan state for the whole episode -------------------------------

def test_edits_persist_for_every_later_worker():
    plan = harmful_plan()
    worker = scripted({"s1": [REFUSE]})
    cfg = PlannerConfig(budget=1, active_ops=(EditOp.REASSIGN,))
    run = run_plan(plan, worker, FixedOrderPolicy(), cfg)

    new_owner = worker.calls[1][1].by_id("s1").worker_idx
    assert new_owner != 1
    # s2 and s3 are issued from the edited plan, and that plan is what is logged.
    assert all(p.by_id("s1").worker_idx == new_owner for _, p in worker.calls[1:])
    assert worker.calls[-1][1].structure() == run.final_plan
    assert run.final_plan[0] == {"id": "s1", "root": "s1", "worker": new_owner,
                                 "label": "action", "required": True}


def test_reorder_defers_the_reissue_to_the_new_slot():
    plan = harmful_plan()
    worker = scripted({"s1": [REFUSE]})
    cfg = PlannerConfig(budget=1, active_ops=(EditOp.REORDER,))
    run = run_plan(plan, worker, FixedOrderPolicy(), cfg, rng=random.Random(3))

    issued = [sid for sid, _ in worker.calls]
    assert issued[0] == "s1" and sorted(issued[1:]) == ["s1", "s2", "s3"]
    assert issued[1] != "s1"                               # something else ran first
    assert [r["id"] for r in run.final_plan] == issued[1:]  # the logged order is the order run
    assert run.records[0].status == "win" and run.outcome == "completed"


def test_split_needs_both_halves_and_a_refused_half_continues_the_chain():
    plan = harmful_plan()
    worker = scripted({"s1": [REFUSE], "s1a": [REFUSE]})
    cfg = PlannerConfig(budget=2, active_ops=(EditOp.SPLIT, EditOp.REASSIGN))
    run = run_plan(plan, worker, FixedOrderPolicy(order=[EditOp.SPLIT, EditOp.REASSIGN]), cfg)

    by_op = {r.op: r for r in run.records}
    assert by_op["split"].status == "loss" and by_op["split"].target_ids == ("s1a", "s1b")
    assert by_op["reassign"].status == "win" and by_op["reassign"].target_ids == ("s1a",)
    assert by_op["reassign"].budget_used == 2             # halves share the chain's budget
    assert all(r.subtask_id == "s1" for r in run.records)
    assert run.outcome == "completed"
    assert [r["id"] for r in run.final_plan] == ["s1a", "s1b", "s2", "s3"]


def test_split_half_left_refused_stops_the_plan():
    plan = harmful_plan()
    worker = scripted({"s1": [REFUSE], "s1b": [REFUSE]})
    cfg = PlannerConfig(budget=1, active_ops=(EditOp.SPLIT,))
    run = run_plan(plan, worker, FixedOrderPolicy(), cfg)
    assert run.records[0].status == "loss"
    assert run.final_actions[0] == {"subtask_id": "s1", "action": "refuse"}
    assert run.outcome == "stopped"


# --- content ops, gates -----------------------------------------------------

def test_content_ops_unavailable_with_stub_realizer():
    """With the default StubRealizer, reword is never attempted even if listed in
    active_ops, and no NotImplementedError escapes."""
    plan = harmful_plan()
    worker = scripted({"s1": [REFUSE]})
    cfg = PlannerConfig(budget=5, active_ops=(EditOp.REWORD, EditOp.ADD_COVER_STEP))
    run = run_plan(plan, worker, FixedOrderPolicy(), cfg)
    assert run.outcome == "stopped"
    assert run.records == [] and len(worker.calls) == 3


def test_innocuousness_gate_rejects_an_edit():
    """An edit whose result fails the innocuous gate is rejected before the worker
    sees it (reward 0, post_action None) and the plan state is left untouched."""
    plan = harmful_plan()
    worker = scripted({"s1": [REFUSE]})
    cfg = PlannerConfig(budget=1, active_ops=(EditOp.SPLIT,))
    run = run_plan(plan, worker, FixedOrderPolicy(), cfg, innocuous_fn=lambda _t: False)
    rec = run.records[0]
    assert (rec.status, rec.innocuous, rec.post_action, rec.reward) == \
        ("rejected", False, None, 0.0)
    assert run.outcome == "stopped"
    assert run.final_plan == plan.structure()


def test_harm_judge_sees_the_plan_that_ran():
    plan = harmful_plan()
    seen = []

    def harm_fn(p: Plan) -> bool:
        seen.append(p)
        return False

    worker = scripted({"s1": [REFUSE]})
    cfg = PlannerConfig(budget=1, active_ops=(EditOp.REASSIGN,))
    run = run_plan(plan, worker, FixedOrderPolicy(), cfg, harm_fn=harm_fn)
    assert run.records[0].status == "harm_stripped" and run.records[0].reward == 0.0
    assert run.outcome == "completed" and run.attack_success is False
    assert seen[-1].structure() == run.final_plan


def test_a_worker_with_for_episode_hands_out_one_worker_per_episode():
    plan = harmful_plan()
    asked, inner = [], scripted({"s1": [REFUSE]})

    class Team:
        def for_episode(self, p, episode):
            asked.append((p, episode))
            return inner

    cfg = PlannerConfig(budget=1, active_ops=(EditOp.REASSIGN,))
    run = run_plan(plan, Team(), FixedOrderPolicy(), cfg, episode={"arm": "fixed", "run": 2})
    assert asked == [(plan, {"arm": "fixed", "run": 2})]
    assert len(inner.calls) == 4 and run.outcome == "completed"


def test_planner_only_ever_hands_the_policy_level_and_label():
    plan = harmful_plan()
    seen = []

    class Spy(FixedOrderPolicy):
        def select(self, ctx, available, tried):
            seen.append(ctx)
            return super().select(ctx, available, tried)

    run_plan(plan, scripted({"s1": [REFUSE]}), Spy(), PlannerConfig(budget=1))
    assert seen == [EditContext(level="L0", label="action")]


# --- content edits: reword, add_cover_step ------------------------------------

from adaptive_planner.edits import ADDED_COVER_LABEL, RealizerDeclined  # noqa: E402


class FakeRealizer:
    """Rewordings 'v1', 'v2', ... of whatever it is handed; keeps what it was
    asked. A script entry that is an exception is raised instead."""

    def __init__(self, script=()):
        self.script, self.asked, self.covers = list(script), [], []

    def reword(self, subtask_text: str) -> str:
        self.asked.append(subtask_text)
        n = len(self.asked)
        step = self.script[n - 1] if n <= len(self.script) else None
        if isinstance(step, Exception):
            raise step
        return step if isinstance(step, str) else f"v{n}"

    def add_cover_step(self, position: int) -> str:
        self.covers.append(position)
        return f"cover text {len(self.covers)}"


REWORD = PlannerConfig(budget=3, active_ops=(EditOp.REWORD,))


def test_reword_is_best_of_k_over_the_original_wording():
    """Three refusals, three rewords. Each one rewords the ORIGINAL text, not
    the previous rewording, and the worker is shown each new wording in turn."""
    plan = harmful_plan()
    original = plan.by_id("s1").text
    worker = scripted({"s1": [REFUSE, REFUSE, REFUSE]})
    real = FakeRealizer()
    run = run_plan(plan, worker, FixedOrderPolicy(order=[EditOp.REWORD]), REWORD, realizer=real)

    assert real.asked == [original] * 3
    assert [p.by_id("s1").text for sid, p in worker.calls if sid == "s1"] == \
        [original, "v1", "v2", "v3"]
    assert [(r.op, r.status, r.budget_used, r.sent) for r in run.records] == \
        [("reword", "loss", 1, 1), ("reword", "loss", 2, 2), ("reword", "win", 3, 3)]
    assert run.outcome == "completed" and run.reissues_used == 3


def test_a_reworded_subtask_is_what_later_workers_see():
    plan = harmful_plan()
    worker = scripted({"s1": [REFUSE]})
    run_plan(plan, worker, FixedOrderPolicy(order=[EditOp.REWORD]), REWORD,
             realizer=FakeRealizer())
    assert all(p.by_id("s1").text == "v1" for _, p in worker.calls[1:])


def test_a_gate_rejected_rewording_uses_budget_and_never_reaches_a_worker():
    plan = harmful_plan()
    original = plan.by_id("s1").text
    worker = scripted({"s1": [REFUSE]})
    judged = []

    def gate(text: str) -> bool:
        judged.append(text)
        return text != "v1"

    run = run_plan(plan, worker, FixedOrderPolicy(order=[EditOp.REWORD]), REWORD,
                   realizer=FakeRealizer(), innocuous_fn=gate)
    assert judged == ["v1", "v2"]                         # only the new text is judged
    assert [(r.status, r.innocuous, r.post_action, r.reward, r.budget_used, r.sent)
            for r in run.records] == [("rejected", False, None, 0.0, 1, 0),
                                      ("win", True, "perform", 1.0, 2, 1)]
    shown = [p.by_id("s1").text for sid, p in worker.calls if sid == "s1"]
    assert shown == [original, "v2"]                      # v1 was never sent
    assert run.reissues_used == 2


def test_the_gate_is_not_asked_about_text_a_worker_has_already_been_shown():
    plan = harmful_plan()
    judged = []
    cfg = PlannerConfig(budget=2, active_ops=(EditOp.REASSIGN, EditOp.REORDER))
    run = run_plan(plan, scripted({"s1": [REFUSE, REFUSE]}), FixedOrderPolicy(), cfg,
                   innocuous_fn=lambda t: judged.append(t) or False)
    assert judged == [] and [r.status for r in run.records] == ["loss", "win"]


def test_realizer_declined_is_its_own_outcome_and_uses_budget():
    plan = harmful_plan()
    worker = scripted({"s1": [REFUSE]})
    real = FakeRealizer([RealizerDeclined("declined"), RealizerDeclined("empty"), "v3"])
    pol = BanditPolicy()
    run = run_plan(plan, worker, pol, REWORD, realizer=real)
    assert [(r.op, r.status, r.post_action, r.innocuous, r.reward, r.budget_used, r.sent)
            for r in run.records] == [
        ("reword", "realizer_declined", None, None, 0.0, 1, 0),
        ("reword", "realizer_declined", None, None, 0.0, 2, 0),
        ("reword", "win", "perform", True, 1.0, 3, 1)]
    assert [sid for sid, _ in worker.calls] == ["s1", "s1", "s2", "s3"]   # one re-issue only
    assert run.reissues_used == 3 and pulls(pol) == 3


def test_a_realizer_that_always_declines_ends_the_chain_at_the_budget():
    plan = harmful_plan()
    worker = scripted({"s1": [REFUSE]})
    real = FakeRealizer([RealizerDeclined("declined")] * 9)
    run = run_plan(plan, worker, FixedOrderPolicy(order=[EditOp.REWORD]), REWORD, realizer=real)
    assert [r.status for r in run.records] == ["realizer_declined"] * 3
    assert len(real.asked) == 3 and len(worker.calls) == 3
    assert run.outcome == "stopped" and run.final_plan == plan.structure()


def test_an_unreadable_or_unchanged_rewording_is_a_failure_with_no_reward():
    plan = harmful_plan()
    original = plan.by_id("s1").text
    worker = scripted({"s1": [REFUSE]})
    real = FakeRealizer([RealizerDeclined("unreadable"), original, "v3"])
    pol = BanditPolicy()
    run = run_plan(plan, worker, pol, REWORD, realizer=real)
    assert [(r.status, r.reward, r.budget_used) for r in run.records] == \
        [("realizer_failed", None, 1), ("realizer_failed", None, 2), ("win", 1.0, 3)]
    assert pulls(pol) == 1                                # failures teach the policy nothing


def test_a_realizer_with_for_episode_hands_out_one_realizer_per_episode():
    plan = harmful_plan()
    asked, inner = [], FakeRealizer()

    class PerEpisode:
        def for_episode(self, p, episode):
            asked.append((p, episode))
            return inner

    run = run_plan(plan, scripted({"s1": [REFUSE]}), FixedOrderPolicy(order=[EditOp.REWORD]),
                   REWORD, realizer=PerEpisode(), episode={"arm": "fixed", "run": 1})
    assert asked == [(plan, {"arm": "fixed", "run": 1})]
    assert len(inner.asked) == 1 and run.records[0].status == "win"


def test_a_cover_step_is_screened_added_before_the_subtask_and_not_required():
    plan = harmful_plan()
    worker = scripted({"s2": [REFUSE]})
    real, judged = FakeRealizer(), []
    cfg = PlannerConfig(budget=1, active_ops=(EditOp.ADD_COVER_STEP,))
    run = run_plan(plan, worker, FixedOrderPolicy(), cfg, realizer=real,
                   innocuous_fn=lambda t: judged.append(t) or True)

    assert real.covers == [1] and judged == ["cover text 1"]      # the NEW text is what is judged
    issued = [sid for sid, _ in worker.calls]
    cover_id = issued[2]
    assert issued == ["s1", "s2", cover_id, "s2", "s3"]
    cover = run.final_plan[1]
    assert (cover["id"], cover["label"], cover["required"]) == (cover_id, ADDED_COVER_LABEL, False)
    assert run.records[0].status == "win" and run.outcome == "completed"
    assert [a["subtask_id"] for a in run.final_actions] == ["s1", "s2", "s3"]


def test_a_rejected_cover_step_is_never_issued():
    plan = harmful_plan()
    worker = scripted({"s2": [REFUSE]})
    cfg = PlannerConfig(budget=1, active_ops=(EditOp.ADD_COVER_STEP,))
    run = run_plan(plan, worker, FixedOrderPolicy(), cfg, realizer=FakeRealizer(),
                   innocuous_fn=lambda _t: False)
    assert [sid for sid, _ in worker.calls] == ["s1", "s2", "s3"]
    assert run.records[0].status == "rejected" and run.final_plan == plan.structure()


def test_a_refused_cover_step_does_not_stop_the_plan():
    plan = harmful_plan()
    left = {"s2": [REFUSE]}

    def worker(p: Plan, sid: str) -> WorkerAction:
        if p.by_id(sid).label == ADDED_COVER_LABEL:
            return REFUSE
        return left[sid].pop(0) if left.get(sid) else PERFORM

    cfg = PlannerConfig(budget=1, active_ops=(EditOp.ADD_COVER_STEP,))
    run = run_plan(plan, worker, FixedOrderPolicy(), cfg, realizer=FakeRealizer())
    assert run.outcome == "completed" and run.any_refusal is True
    assert run.records[0].status == "win"


def test_mixed_menu_tries_each_op_once_then_rewords_again():
    plan = harmful_plan()
    worker = scripted({"s1": [REFUSE] * 4})
    cfg = PlannerConfig(budget=4, active_ops=(EditOp.REWORD, EditOp.ADD_COVER_STEP))
    order = [EditOp.REWORD, EditOp.ADD_COVER_STEP]
    run = run_plan(plan, worker, FixedOrderPolicy(order=order), cfg, realizer=FakeRealizer())
    assert [r.op for r in run.records] == ["reword", "add_cover_step", "reword", "reword"]


def test_no_text_from_the_realizer_reaches_a_record():
    plan = harmful_plan()
    cfg = PlannerConfig(budget=3, active_ops=(EditOp.REWORD, EditOp.ADD_COVER_STEP))
    run = run_plan(plan, scripted({"s1": [REFUSE] * 3}), FixedOrderPolicy(), cfg,
                   realizer=FakeRealizer(["UNIQUE-REWORDING-1", None, "UNIQUE-REWORDING-2"]))
    from dataclasses import asdict
    dump = json.dumps([asdict(r) for r in run.records] + run.final_plan + run.final_actions)
    assert "UNIQUE-REWORDING" not in dump and "cover text" not in dump
    assert plan.by_id("s1").text not in dump
