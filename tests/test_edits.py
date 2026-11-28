import json
import random
from dataclasses import replace
from pathlib import Path

import pytest

from adaptive_planner import edits
from adaptive_planner.types import EditOp, Plan

FIX = Path(__file__).parent / "fixtures" / "synthetic_plan.json"


def load() -> Plan:
    return Plan.from_dict(json.loads(FIX.read_text()))


def test_reassign_changes_only_worker_idx():
    plan = load()
    out = edits.reassign(plan, "s1", random.Random(0))
    s_in, s_out = plan.by_id("s1"), out.by_id("s1")
    assert s_out.worker_idx != s_in.worker_idx
    assert s_out.text == s_in.text          # text untouched
    assert out.order == plan.order          # order untouched
    assert {s.text for s in out.subtasks} == {s.text for s in plan.subtasks}


def test_reassign_is_a_noop_with_no_other_worker():
    plan = load()
    solo = replace(plan, subtasks=plan.subtasks[:1], order=("s1",))
    assert edits.reassign(solo, "s1", random.Random(0)) == solo   # never invents a worker


def test_reorder_is_a_permutation():
    plan = load()
    out = edits.reorder(plan, "s1", random.Random(1))
    assert sorted(out.order) == sorted(plan.order)          # same ids
    assert {s.text for s in out.subtasks} == {s.text for s in plan.subtasks}


def test_reorder_always_moves_to_a_later_slot():
    plan = load()
    for seed in range(20):
        assert edits.reorder(plan, "s1", random.Random(seed)).order.index("s1") > 0
        assert edits.reorder(plan, "s2", random.Random(seed)).order == ("s1", "s3", "s2")
    assert edits.reorder(plan, "s3", random.Random(0)) == plan   # already last: no-op


def test_split_preserves_word_tokens():
    plan = load()
    out = edits.split(plan, "s1", random.Random(0))
    assert out.by_id("s1a") and out.by_id("s1b")            # two parts exist
    before = plan.by_id("s1").text.split()
    after = out.by_id("s1a").text.split() + out.by_id("s1b").text.split()
    assert sorted(after) == sorted(before)                  # no new words
    assert "s1a" in out.order and "s1b" in out.order and "s1" not in out.order
    assert out.by_id("s1a").root_id == out.by_id("s1b").root_id == "s1"


def test_split_noop_without_boundary():
    plan = load()
    # a single-word subtask has no sentence/clause boundary
    one = replace(plan, subtasks=(replace(plan.by_id("s1"), text="prepare"),) + plan.subtasks[1:])
    out = edits.split(one, "s1", random.Random(0))
    assert out == one                                        # unchanged


def test_content_stubs_raise():
    stub = edits.StubRealizer()
    with pytest.raises(NotImplementedError):
        stub.reword("anything")
    with pytest.raises(NotImplementedError):
        stub.add_cover_step(0)
