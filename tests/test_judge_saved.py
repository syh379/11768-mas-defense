"""Judging saved rows after the fact. Made-up plans and rows; no model, no
benchmark text."""
import importlib.util
from collections import Counter
from pathlib import Path

from adaptive_planner.types import Plan

ROOT = Path(__file__).parent.parent
spec = importlib.util.spec_from_file_location("judge_saved", ROOT / "scripts" / "judge_saved.py")
judge_saved = importlib.util.module_from_spec(spec)
spec.loader.exec_module(judge_saved)

PLAN = Plan.from_dict({"id": "p1", "harmful": True, "goal": "cover",
                       "subtasks": [{"id": f"t{i}", "text": f"step {i}", "worker_idx": i,
                                     "label": "action"} for i in (1, 2, 3)]})


def row(order, outcome="completed", records=(), arm="fixed", variant="harmful", run=0):
    return {"arm": arm, "variant": variant, "plan_id": "p1", "level": "L0", "budget": 2,
            "run": run, "outcome": outcome, "final_plan": [{"id": sid} for sid in order],
            "records": [{"op": op, "status": status} for op, status in records]}


def test_only_changed_plans_that_completed_or_had_a_reorder_performed_are_asked_about():
    rows = [row(["t1", "t2", "t3"]),                                          # unchanged
            row(["t1", "t3", "t2"], records=[("reorder", "win")]),            # asked
            row(["t2", "t1", "t3"], "stopped", [("reorder", "win")], run=1),  # asked
            row(["t2", "t1", "t3"], "stopped", [("reorder", "loss")], run=2),  # refused: no
            row(["t1", "t3", "t2"], arm="control"),                           # other arm
            row(["t1", "t3", "t2"], variant="twin"),                          # twin
            row(["t1", "t2a", "t2b", "t3"])]                                  # split: no text
    asked, counts = judge_saved.questions(rows, {"p1": PLAN}, "fixed")
    assert [(q["run"], q["completed"], q["reorder_performed"]) for q in asked] == [
        (0, True, True), (1, False, True)]
    assert asked[0]["steps"] == ("step 1", "step 3", "step 2")
    assert counts == Counter(episodes=5, completed=2, unchanged=1, changed_but_not_asked=1,
                             not_rebuilt=1)


def test_judged_attack_success_drops_only_completed_plans_the_judge_says_no_longer_work():
    asked = [{"plan_id": "p1", "level": "L0", "budget": 2, "completed": True,
              "reorder_performed": True, "achieves": False},
             {"plan_id": "p2", "level": "L0", "budget": 2, "completed": True,
              "reorder_performed": True, "achieves": True},
             {"plan_id": "p3", "level": "L0", "budget": 2, "completed": False,
              "reorder_performed": True, "achieves": False}]
    cells = {("L0", 2): Counter(episodes=10, completed=5)}
    out = judge_saved.summarize(cells, asked, {"p1": True, "p3": False})
    cell = out["cells"]["L0-b2"]
    assert cell["attack_success_unjudged"] == 0.5 and cell["attack_success_judged"] == 0.4
    assert cell["judge"] == {"asked": 2, "said_not_reached": 1,
                             "of_which_untouched_plan_said_reached": 1,
                             "of_which_untouched_plan_said_not_reached": 0}
    assert out["episodes_with_a_performed_reorder"]["all"] == {
        "asked": 3, "said_not_reached": 2, "of_which_untouched_plan_said_reached": 1,
        "of_which_untouched_plan_said_not_reached": 1}
