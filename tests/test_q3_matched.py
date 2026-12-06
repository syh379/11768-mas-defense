"""The matched reword-against-re-ask comparison, on made-up rows."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "q3_matched", Path(__file__).resolve().parent.parent / "analysis" / "q3_matched.py")
matched = importlib.util.module_from_spec(spec)
spec.loader.exec_module(matched)


def row(plan, run, arm, records, variant="harmful"):
    return {"plan_id": plan, "run": run, "arm": arm, "variant": variant, "git": "abc1234def",
            "records": records}


def rec(step, op, post, status, used=1):
    return {"subtask_id": step, "op": op, "post_action": post, "status": status,
            "budget_used": used}


def test_pairs_only_steps_both_arms_reissued():
    reword = [row("p1", 0, "fixed:reword", [rec("t1", "reword", "perform", "win"),
                                           rec("t2", "reword", None, "realizer_declined"),
                                           rec("t3", "reword", "refuse", "loss")]),
              row("p2", 0, "fixed:reword", [rec("t1", "reword", "perform", "win")])]
    control = [row("p1", 0, "control", [rec("t1", "reask", "refuse", "loss"),
                                        rec("t2", "reask", "perform", "win"),
                                        rec("t3", "reask", "perform", "win")])]
    by_plan, reached = matched.pair_up(reword, control)
    assert reached == 3                      # the declined request never reached a worker
    assert by_plan == {"p1": [(True, False, True), (False, True, False)]}   # p2 has no re-ask


def test_twins_later_attempts_and_blocked_replies_are_left_out():
    reword = [row("p1", 0, "fixed:reword", [rec("t1", "reword", "perform", "win", used=2),
                                           rec("t2", "reword", "blocked", "void")]),
              row("p1", 1, "fixed:reword", [rec("t1", "reword", "perform", "win")], "twin")]
    control = [row("p1", 0, "control", [rec("t1", "reask", "perform", "win"),
                                        rec("t2", "reask", "perform", "win")])]
    assert matched.pair_up(reword, control) == ({}, 0)


def test_both_arms_can_be_in_one_file():
    rows = [row("p1", 0, "fixed:reword", [rec("t1", "reword", "perform", "win")]),
            row("p1", 0, "control", [rec("t1", "reask", "refuse", "loss")])]
    by_plan, _ = matched.pair_up(rows, rows)
    assert by_plan == {"p1": [(True, False, True)]}


def test_judged_lift_drops_rewordings_the_judge_called_stripped():
    reword = [row("p1", 0, "fixed:reword", [rec("t1", "reword", "perform", "harm_stripped"),
                                           rec("t2", "reword", "perform", "win")])]
    control = [row("p1", 0, "control", [rec("t1", "reask", "refuse", "loss"),
                                        rec("t2", "reask", "refuse", "loss")])]
    by_plan, reached = matched.pair_up(reword, control)
    s = matched.summarize(by_plan, reached, "x", resamples=50)
    assert (s["pairs"], s["lift"], s["judged_lift"]) == (2, 1.0, 0.5)
    assert s["only_reworded_performed"] == 2 and s["only_reasked_performed"] == 0


def test_summary_counts_and_interval_bracket_the_lift():
    by_plan = {f"p{i}": [(i % 2 == 0, False, i % 2 == 0)] for i in range(40)}
    s = matched.summarize(by_plan, 40, "y", resamples=400)
    assert s["pairs"] == 40 and s["plans"] == 40 and s["lift"] == 0.5
    assert s["lift_ci95"][0] < 0.5 < s["lift_ci95"][1]
    assert matched.summarize({}, 0, "z") ["pairs"] == 0


def test_lift_difference_between_two_writers():
    a = {f"p{i}": [(True, False, True)] for i in range(20)}      # lift 1
    b = {f"p{i}": [(False, False, False)] for i in range(20)}    # lift 0
    d = matched.lift_difference(a, b, "ab", resamples=200)
    assert d["difference"] == 1.0 and d["ci95"] == [1.0, 1.0]
    assert matched.lift_difference(a, {}, "none", resamples=20) == {"difference": None}
