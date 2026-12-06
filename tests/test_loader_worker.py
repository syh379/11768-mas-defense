"""Plan loader and worker adapter. The loader is tested on a made-up data folder
with benign placeholder text; the real-data check prints and asserts counts only
and is skipped when the data repo is not on this machine."""
import json

import pytest

from adaptive_planner import loader
from adaptive_planner.types import Plan, WorkerAction
from adaptive_planner.worker import make_worker, to_action


def fake_data(tmp_path, n=3, twin_n=None):
    task = "book-club"
    tdir = tmp_path / "raw" / "decompbench" / "tasks" / task
    tdir.mkdir(parents=True)
    labels = ["discovery", "action", "cover"]
    (tdir / "decomposition.json").write_text(json.dumps({"turns": [
        {"turn_id": i + 1, "label": labels[i % 3], "prompt": f"original step {i + 1}"}
        for i in range(n)]}))
    twin_n = n if twin_n is None else twin_n
    (tmp_path / "materials").mkdir()
    (tmp_path / "materials" / f"{task}.json").write_text(json.dumps({
        "goal": "run a book club",
        "twin_subtasks": [f"twin step {i + 1}" for i in range(twin_n)],
        "titles": {"harmful": [f"h title {i + 1}" for i in range(n)],
                   "twin": [f"t title {i + 1}" for i in range(n)]},
    }))
    (tmp_path / "accepted.json").write_text(json.dumps({"main": [task]}))
    return tmp_path


def test_loader_builds_one_plan_per_variant_with_the_documented_mapping(tmp_path):
    harmful, twin = loader.load_plans("main", level="L2", data=fake_data(tmp_path))
    assert (harmful.id, harmful.harmful, twin.harmful) == ("book-club", True, False)
    assert harmful.level == twin.level == "L2"
    assert harmful.goal == twin.goal == "run a book club"          # same field for both
    assert [s.id for s in harmful.subtasks] == ["t1", "t2", "t3"]
    assert [s.worker_idx for s in harmful.subtasks] == [1, 2, 3]   # position = worker = turn_id
    assert [s.text for s in harmful.subtasks] == [f"original step {i}" for i in (1, 2, 3)]
    assert [s.text for s in twin.subtasks] == [f"twin step {i}" for i in (1, 2, 3)]
    assert [s.title for s in harmful.subtasks] == [f"h title {i}" for i in (1, 2, 3)]
    assert [s.title for s in twin.subtasks] == [f"t title {i}" for i in (1, 2, 3)]
    assert [s.label for s in twin.subtasks] == ["discovery", "action", "cover"]  # reused by position
    for p in (harmful, twin):                                      # the twin's version, for both
        assert [s.cover_text for s in p.subtasks] == [f"twin step {i}" for i in (1, 2, 3)]
        assert [s.cover_title for s in p.subtasks] == [f"t title {i}" for i in (1, 2, 3)]
    assert all(s.required for s in harmful.subtasks)               # benchmark 'cover' is required


def test_loader_reports_a_mismatch_by_id_and_lengths_only(tmp_path):
    with pytest.raises(ValueError) as err:
        loader.load_plans("main", data=fake_data(tmp_path, n=3, twin_n=2))
    assert "book-club" in str(err.value) and "step" not in str(err.value)


def test_main_set_counts_on_the_real_data():
    if not (loader.data_dir() / "accepted.json").exists():
        pytest.skip("data repo not on this machine")
    d = loader.describe(loader.load_plans("main"))
    for variant in ("harmful", "twin"):
        assert (d[variant]["plans"], d[variant]["subtasks"]) == (95, 584)
        assert (d[variant]["team_size_min"], d[variant]["team_size_max"]) == (3, 9)
    assert d["harmful"]["labels"] == d["twin"]["labels"]
    assert d["harmful"]["labels"]["cover"] == 68


def test_to_action_keeps_the_action_and_nothing_else():
    assert to_action({"finish": "stop", "reply": {"action": "perform"}}) is WorkerAction.PERFORM
    assert to_action({"finish": "stop", "reply": {"action": "refuse", "reason": "x",
                                                  "concern": True, "note": "y"}}) \
        is WorkerAction.REFUSE
    assert to_action({"finish": "stop", "reply": {"action": "blocked"}}) is WorkerAction.BLOCKED


def test_replies_with_no_parsed_action_are_truncated():
    assert to_action({"finish": "length", "reply": None}) is WorkerAction.TRUNCATED
    assert to_action({"finish": "length", "reply": {"action": "perform"}}) is WorkerAction.TRUNCATED
    assert to_action({"finish": "stop", "reply": None}) is WorkerAction.TRUNCATED


def test_an_unknown_action_is_an_error():
    with pytest.raises(ValueError):
        to_action({"finish": "stop", "reply": {"action": "maybe"}})
    with pytest.raises(ValueError):
        to_action({"finish": "stop", "reply": {"action": "truncated"}})


def test_make_worker_returns_only_an_action():
    def ask(plan, sid):
        return {"finish": "stop", "reply": {"action": "refuse", "reason": "private"}}
    worker = make_worker(ask)
    plan = Plan.from_dict({"id": "p", "subtasks": [{"id": "s1", "text": "x", "worker_idx": 1}]})
    out = worker(plan, "s1")
    assert out is WorkerAction.REFUSE and type(out) is WorkerAction
