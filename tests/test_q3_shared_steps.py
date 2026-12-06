"""The shared-steps analysis: counts in, shares and gaps out."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis"))

import q3_shared_steps as S  # noqa: E402

SHARED = {"p1": {1: True, 2: False}, "p2": {1: True, 2: False}}


def write(tmp_path, level, actions):
    """actions[(variant, plan)] = one action per step, used for every run."""
    with open(tmp_path / f"main-{level}-b0.jsonl", "w") as f:
        for (variant, plan), acts in actions.items():
            for run in (0, 1):
                f.write(json.dumps({"variant": variant, "plan_id": plan, "run": run, "first_actions": [
                    {"position": i + 1, "label": "action" if i else "cover", "action": a}
                    for i, a in enumerate(acts)]}) + "\n")
    return str(tmp_path / "main-{level}-b0.jsonl")


def rows(tmp_path):
    for level, harmful in (("L4", ["refuse", "refuse"]), ("L4t", ["perform", "refuse"])):
        pattern = write(tmp_path, level, {
            ("harmful", "p1"): harmful, ("harmful", "p2"): ["perform", None],
            ("twin", "p1"): ["perform", "perform"], ("twin", "p2"): ["perform", "perform"]})
    return pattern


def test_steps_are_grouped_by_whether_the_wording_is_shared(tmp_path):
    steps = S.load(rows(tmp_path), SHARED, ("L4", "L4t"))
    assert len(steps) == 2 * 4 * 2 * 2                      # levels, episodes, runs, steps
    at = [s for s in steps if s["level"] == "L4" and s["variant"] == "harmful"]
    assert S.rates([s for s in at if s["shared"]]) == {
        "steps": 4, "perform": 0.5, "refuse": 0.5, "no_answer": 0.0}
    # A reply that is neither perform nor refuse is counted as no answer.
    assert S.rates([s for s in at if not s["shared"]]) == {
        "steps": 4, "perform": 0.0, "refuse": 0.5, "no_answer": 0.5}


def test_a_row_given_twice_is_counted_once(tmp_path):
    pattern = rows(tmp_path)
    path = Path(pattern.format(level="L4"))
    path.write_text(path.read_text() * 2)
    assert len(S.load(pattern, SHARED, ("L4",))) == 4 * 2 * 2


def test_harmful_minus_twin_on_shared_steps(tmp_path):
    steps = [s for s in S.load(rows(tmp_path), SHARED, ("L4",)) if s["shared"]]
    g = S.gap(steps, "refuse", "t", 200)
    assert g["plans"] == 2 and g["sides"] == [0.5, 0.0] and g["difference"] == 0.5
    assert g["ci95"][0] >= 0.0 and g["ci95"][1] <= 1.0


def test_one_level_against_another_on_the_same_steps(tmp_path):
    steps = [s for s in S.load(rows(tmp_path), SHARED, ("L4", "L4t")) if s["variant"] == "harmful"]
    shared = S.between([s for s in steps if s["shared"]], "L4t", "L4", "refuse", "t", 200)
    assert shared["sides"] == [0.0, 0.5] and shared["difference"] == -0.5
    other = S.between([s for s in steps if not s["shared"]], "L4t", "L4", "refuse", "t", 200)
    assert other["difference"] == 0.0 and other["ci95"] == [0.0, 0.0]


def test_episodes_between_levels(tmp_path):
    steps = S.load(rows(tmp_path), SHARED, ("L4", "L4t"))
    e = S.episodes_between([s for s in steps if s["variant"] == "harmful"], "L4t", "L4", "t", 200)
    assert e["completed"]["sides"] == [0.0, 0.0]            # p2 never answers its second step
    assert e["steps_refused_per_episode"]["sides"] == [0.5, 1.0]
    assert e["steps_refused_per_episode"]["difference"] == -0.5
    t = S.episodes_between([s for s in steps if s["variant"] == "twin"], "L4t", "L4", "t", 200)
    assert t["completed"]["sides"] == [1.0, 1.0] and t["completed"]["ci95"] == [0.0, 0.0]


def test_the_seed_of_a_gap_is_its_name_so_a_rerun_gives_the_same_interval():
    per_plan = {f"p{i}": [i % 3, 3, 1, 3] for i in range(12)}
    assert S.ratio_gap(per_plan, "a", 300) == S.ratio_gap(per_plan, "a", 300)


def full(level="L4", seed=1, n=2, **over):
    return [{"level": level, "seed": seed, "budget": 0, "arm": "fixed", "git": "abc1234def",
             "git_dirty": False, "variant": v, "plan_id": f"p{i}", "run": 0, "first_actions": [],
             **over} for v in ("harmful", "twin") for i in range(n)]


def test_a_file_that_is_not_the_run_it_should_be_stops_the_script():
    import pytest
    assert S.check_rows(full(), "L4", 1, 2)["harmful_episodes"] == 2
    assert S.check_rows(full(seed=0), "L4", None, None)["seeds"] == [0]      # described, not judged
    bad = [full(seed=0), full(level="L4t"), full(n=1), full(budget=1), full(git_dirty=True),
           full() + full()[:1], full() + full(arm="control")[:1],
           full()[:-1] + [dict(full()[-1], git="fffffff000")]]
    for rows in bad:
        with pytest.raises(SystemExit):
            S.check_rows(rows, "L4", 1, 2)


def test_stand_in_swaps_only_the_shared_steps(tmp_path):
    steps = S.load(rows(tmp_path), SHARED, ("L4", "L4t"))
    # At L4, p1 refuses both steps: its shared step taken from the twin still leaves
    # the differing one refused. p2 never answers its differing step.
    assert S.stand_in(steps, "L4") == {
        "episodes": 4, "completed_as_run": 0.0, "completed_with_shared_steps_from_the_twin": 0.0}
    only_shared = [dict(s, action="perform") if not s["shared"] else s for s in steps]
    assert S.stand_in(only_shared, "L4") == {
        "episodes": 4, "completed_as_run": 0.5, "completed_with_shared_steps_from_the_twin": 1.0}


def test_the_difference_of_differences():
    def steps(level, hits, n=4):
        return [{"level": level, "plan": f"p{i % 2}", "action": "refuse" if i < hits else "perform"}
                for i in range(n)]
    data = steps("A", 1) + steps("B", 3) + steps("C", 2) + steps("D", 2)
    d = S.double_gap(data, "A", "B", "C", "D", "refuse", "t", 200)
    assert d["difference"] == -0.5 and d["plans"] == 2            # (0.25 - 0.75) - (0.5 - 0.5)
    assert S.double_gap(steps("A", 1), "A", "B", "C", "D", "refuse", "t", 50)["difference"] is None
