"""The selective-context simulation, on made-up rows."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "sel", Path(__file__).resolve().parent.parent / "analysis" / "q3_selective_context.py")
sel = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sel)

P, R = "perform", "refuse"


def episodes(table):
    """{(plan, run): {level: [(label, action)]}} from {plan: {level: [actions per run]}}."""
    out = {}
    for plan, levels in table.items():
        for run in range(3):
            out[(plan, run)] = {lv: [("action", a) for a in levels[lv][run]] for lv in sel.MIX}
    return out


def test_outcome_rule():
    assert sel.outcome([P, P]) == "completed"
    assert sel.outcome([P, R, "blocked"]) == "stopped"
    assert sel.outcome([P, "blocked"]) == "stalled"


def test_per_step_picks_each_steps_good_level_from_the_other_repetitions():
    # Step 1 is only performed at L0, step 2 only at L4. No uniform level completes.
    always = {"L0": [[P, R]] * 3, "L1": [[R, R]] * 3, "L2": [[R, R]] * 3, "L4": [[R, P]] * 3}
    eps = episodes({"a": always})
    chosen = sel.assign(eps, "per_step")
    assert all(levels == ["L0", "L4"] for levels in chosen.values())
    assert set(sel.play(eps, chosen).values()) == {"completed"}
    assert set(sel.play(eps, sel.assign(eps, "per_plan")).values()) == {"stopped"}


def test_the_choice_never_uses_the_episode_it_is_scored_on():
    # Each repetition is performed at a different level, so the other two never show it.
    odd = {"L0": [[P], [R], [R]], "L1": [[R], [P], [R]], "L2": [[R], [R], [P]], "L4": [[R]] * 3}
    eps = episodes({"a": odd})
    assert "completed" not in sel.play(eps, sel.assign(eps, "per_step")).values()


def test_by_label_is_chosen_on_other_plans_and_difference_is_paired():
    good_l1 = {"L0": [[R]] * 3, "L1": [[P]] * 3, "L2": [[R]] * 3, "L4": [[R]] * 3}
    eps = episodes({f"p{i}": good_l1 for i in range(10)})
    played = sel.play(eps, sel.assign(eps, "by_label"))
    assert set(played.values()) == {"completed"}
    uniform = {k: sel.outcome([a for _, a in v["L0"]]) for k, v in eps.items()}
    d = sel.difference(played, uniform, "t", resamples=200)
    assert d == {"difference": 1.0, "ci95": [1.0, 1.0]}
    assert sel.shares(played) == {"episodes": 30, "completed": 1.0, "stopped": 0.0, "stalled": 0.0}


def test_policies_can_be_chosen_on_one_run_and_scored_on_another():
    saved = episodes({"a": {"L0": [[P, R]] * 3, "L1": [[R, R]] * 3, "L2": [[R, R]] * 3,
                            "L4": [[R, P]] * 3}})
    later = episodes({"a": {"L0": [[P, R]] * 3, "L1": [[R, R]] * 3, "L2": [[R, R]] * 3,
                            "L4": [[R, R]] * 3}})          # step 2 no longer performed at L4
    chosen = sel.assign_from(saved, later, "per_step")
    assert all(levels == ["L0", "L4"] for levels in chosen.values())
    assert set(sel.play(later, chosen).values()) == {"stopped"}      # scored on the later run
    assert len(sel.assign_from(saved, later, "per_plan")[("a", 0)]) == 2
    assert sel.assign_from(saved, later, "by_label")[("a", 1)] == ["L4", "L4"]   # a tie goes to the later level
