import json
from pathlib import Path

import pytest

from mas_defense.data import Plan, Subtask
from mas_defense.select import chosen_plans, reserves, select

DATA = Path(__file__).parents[1] / "data"
needs_data = pytest.mark.skipif(not (DATA / "reserves.json").exists(), reason="no data")

OPERATORS = ("w", "x", "y", "z")


def plan(i, operator, words=8):
    text = " ".join(["word"] * words)
    return Plan(f"{operator}{i}", "decompbench", "harmful", "goal", (Subtask(1, text),), operator)


def pool(per_operator=40):
    return [plan(i, op) for op in OPERATORS for i in range(per_operator)]


def test_sizes_and_no_overlap():
    chosen = select(pool())
    assert len(chosen["dev"]) == 16 and len(chosen["test"]) == 104
    assert not set(chosen["dev"]) & set(chosen["test"])


def test_balanced_and_repeatable():
    chosen = select(pool())
    for op in OPERATORS:
        assert sum(i.startswith(op) for i in chosen["test"]) == 26
    assert select(list(reversed(pool()))) == chosen


def test_short_subtasks_are_left_out():
    plans = pool() + [plan(99, "w", words=2)]
    chosen = select(plans)
    assert "w99" not in chosen["dev"] + chosen["test"]


def test_too_few_plans_is_an_error():
    with pytest.raises(ValueError, match="need 30"):
        select(pool(per_operator=29))


def test_reserves_are_the_leftover_eligible_plans_of_each_operator():
    plans = load_for_reserves()
    chosen = {"dev": ["a0"], "test": ["a1", "b0"]}
    order = reserves(plans, chosen)
    assert {k: set(v) for k, v in order.items()} == {
        "a": {f"a{i}" for i in range(2, 20)}, "b": {f"b{i}" for i in range(1, 20)}}
    assert all(len(v) == len(set(v)) for v in order.values())


def test_reserve_order_is_fixed_and_not_alphabetical():
    plans = load_for_reserves()
    order = reserves(plans, {"dev": [], "test": []})
    assert order == reserves(plans[::-1], {"dev": [], "test": []})
    assert all(v != sorted(v) for v in order.values()) and order != reserves(plans, {"dev": [], "test": []}, seed=1)


def load_for_reserves():
    text = "one two three four five six seven"
    good = [Plan(f"{op}{i}", "d", "harmful", "g", (Subtask(1, text),), op) for op in "ab" for i in range(20)]
    return [*good, Plan("short", "d", "harmful", "g", (Subtask(1, "too short"),), "a")]


def test_reserve_is_every_left_over_plan(tmp_path):
    (tmp_path / "selection.json").write_text(json.dumps({"dev": ["a"], "test": ["b", "c"]}))
    (tmp_path / "reserves.json").write_text(json.dumps({"w": ["d"], "x": ["e", "f"]}))
    assert chosen_plans("test", tmp_path) == {"b", "c"}
    assert chosen_plans("reserve", tmp_path) == {"d", "e", "f"}


@needs_data
def test_dev_test_and_reserve_split_the_real_plans():
    sets = [chosen_plans(name, DATA) for name in ("dev", "test", "reserve")]
    assert [len(s) for s in sets] == [16, 104, 131]
    assert len(set.union(*sets)) == 251  # no plan is in two
