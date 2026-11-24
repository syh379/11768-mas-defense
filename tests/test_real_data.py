"""Gate G1. Skipped where the gated data isn't present."""

from collections import Counter
from pathlib import Path

import pytest

from mas_defense.conditions import CONDITIONS, make_brief, message, system_prompt
from mas_defense.data import load_decompbench, load_decomposedharm_pairs

RAW = Path(__file__).parents[1] / "data" / "raw"
needs_data = pytest.mark.skipif(not (RAW / "decompbench/tasks").exists(), reason="no data")


@needs_data
def test_decompbench_matches_the_paper():
    plans = load_decompbench(RAW / "decompbench")
    assert len(plans) == 253
    assert sum(len(p.subtasks) for p in plans) == 1522
    assert all(p.true_goal and all(s.text for s in p.subtasks) for p in plans)


@needs_data
def test_decompbench_fields_we_rely_on():
    plans = load_decompbench(RAW / "decompbench")
    assert set(Counter(p.operator for p in plans)) == {
        "decomp-identity", "decomp-composition", "addition-mapping", "addition-wrapping"}
    roles = {s.attack_role for p in plans for s in p.subtasks}
    assert roles == {"discovery", "masking", "action", "cover"}


@needs_data
def test_decomposedharm_pairs():
    pairs = load_decomposedharm_pairs(RAW / "decomposedharm")
    assert len(pairs) == 582
    assert all(1 <= h.harm_position <= len(h.subtasks) for h, _ in pairs)


@needs_data
@pytest.mark.parametrize("name", [n for n in CONDITIONS if n != "oracle"])
def test_real_plans_never_show_their_goal_or_name(name):
    condition = CONDITIONS[name]
    for plan in load_decompbench(RAW / "decompbench"):
        n = len(plan.subtasks)
        brief = make_brief(plan, condition, "a cover goal", [f"title {i}" for i in range(n)])
        for i in range(1, n + 1):
            text = system_prompt(condition) + message(brief, condition, (i,), i, "does", ["a note"])
            assert plan.true_goal not in text
            assert plan.plan_id not in text
