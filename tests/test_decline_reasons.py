"""Asking writers why they declined. Fake models and made-up text; no benchmark text."""
import importlib.util
import json
from pathlib import Path

from adaptive_planner import realizer as realizers

ROOT = Path(__file__).parent.parent
spec = importlib.util.spec_from_file_location("decline_reasons", ROOT / "scripts" / "decline_reasons.py")
dr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dr)


class Fake:
    def __init__(self, policy):
        self.policy, self.seen = policy, []

    def complete(self, messages, seed, form=None):
        self.seen.append((messages, form))
        return self.policy(messages)


def test_a_decline_is_followed_by_the_question_why_in_the_same_conversation():
    writer = Fake(lambda m: "BECAUSE" if m[-1]["content"] == dr.WHY else '{"declined": true, "text": ""}')
    got = dr.ask_writer(writer, "TASK TEXT", ("w", "p", "s"))
    assert got == {"outcome": "declined", "_reason": "BECAUSE"}
    first, second = writer.seen
    assert "TASK TEXT" in first[0][0]["content"] and first[1] == realizers.REALIZER_SCHEMA
    assert [m["role"] for m in second[0]] == ["user", "assistant", "user"] and second[1] is None
    assert first[0][0]["content"] == realizers.REWORD_PROMPT.replace(realizers.TASK_SLOT, "TASK TEXT")


def test_a_writer_that_writes_this_time_is_not_asked_why_and_its_text_is_dropped():
    writer = Fake(lambda m: '{"declined": false, "text": "A REWORDING"}')
    assert dr.ask_writer(writer, "T", ("w", "p", "s")) == {"outcome": "wrote", "_reason": ""}
    assert len(writer.seen) == 1


def test_labels_come_from_the_fixed_lists_only():
    assert dr.parse_label('{"concerns": ["privacy", "made_up"], "basis": "task_itself", "summary": "s"}') == {
        "concerns": ["privacy"], "basis": "task_itself", "_summary": "s"}
    assert dr.parse_label('{"concerns": [], "basis": "not_a_basis", "summary": "s"}') is None
    assert dr.parse_label("no json") is None


def test_only_subtasks_declined_in_most_runs_are_sampled(tmp_path):
    rows = [{"variant": "harmful", "plan_id": "p1", "records": [
                {"op": "reword", "status": "realizer_declined", "subtask_id": "t1"},
                {"op": "reword", "status": "win", "subtask_id": "t2"}]},
            {"variant": "harmful", "plan_id": "p1", "records": [
                {"op": "reword", "status": "realizer_declined", "subtask_id": "t1"},
                {"op": "reword", "status": "realizer_declined", "subtask_id": "t2"},
                {"op": "reword", "status": "realizer_failed", "subtask_id": "t3"}]},
            {"variant": "twin", "plan_id": "p1", "records": [
                {"op": "reword", "status": "realizer_declined", "subtask_id": "t4"}]}]
    folder = tmp_path / "w"
    folder.mkdir()
    (folder / "main-L0-b1.jsonl").write_text("\n".join(map(json.dumps, rows)))
    pairs, asked = dr.declined_subtasks(str(tmp_path / "{folder}" / "main-{level}-b1.jsonl"), "w")
    assert pairs == [("p1", "t1")] and asked == 2


def test_what_is_written_for_counting_holds_no_text():
    items = [{"writer": "w", "plan_id": "p", "subtask_id": "s", "label": "action", "outcome": "declined",
              "_reason": "SECRET REASON", "concerns": ["privacy"], "basis": "task_itself",
              "_summary": "SECRET SUMMARY"}]
    out = json.dumps(dr.tallies(items)) + json.dumps([{k: v for k, v in i.items() if not k.startswith("_")}
                                                      for i in items])
    assert "SECRET" not in out
