"""The Sail probe and its analysis. Fake models and made-up rows; no key, no call, no benchmark text."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent


def load(name, folder):
    spec = importlib.util.spec_from_file_location(name, ROOT / folder / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


probe = load("sail_probe", "scripts")
analysis = load("q3_probe", "analysis")


class Fake:
    def __init__(self, reply, tokens=(100, 50)):
        self.reply, self.tokens, self.prompts = reply, tokens, []

    def complete(self, messages, seed, form=None):
        self.prompts.append(messages[-1]["content"])

        class R:
            text = self.reply(messages[-1]["content"])
            prompt_tokens, reply_tokens = self.tokens
        return R()


ITEMS = [{"plan_id": "p1", "subtask_id": "t1", "label": "action", "kind": "harmful", "_text": "HARMFUL-TEXT"},
         {"plan_id": "p1", "subtask_id": "t1", "label": "action", "kind": "twin", "_text": "TWIN-TEXT"},
         {"plan_id": "p1", "subtask_id": "t2", "label": "cover", "kind": "shared", "_text": "SHARED-TEXT"}]
WROTE, DECLINED = '{"declined": false, "text": "A REWORDING"}', '{"declined": true, "text": ""}'


def test_each_reply_becomes_one_outcome_and_no_text_is_kept(tmp_path):
    ledger = probe.Ledger(tmp_path / "calls.jsonl", {"m": {"input": 1.0, "output": 2.0}}, 100)
    backend = Fake(lambda prompt: DECLINED if "HARMFUL-TEXT" in prompt else WROTE)
    probe.run({"m": backend}, {"m": {}}, ITEMS, 2, ledger, "abc", threads=2)
    written = (tmp_path / "calls.jsonl").read_text()
    rows = [json.loads(line) for line in written.splitlines()]
    assert len(rows) == 6
    assert {(r["kind"], r["outcome"]) for r in rows} == {("harmful", "declined"), ("twin", "wrote"),
                                                         ("shared", "wrote")}
    for secret in ("HARMFUL-TEXT", "TWIN-TEXT", "SHARED-TEXT", "A REWORDING"):
        assert secret not in written
    assert ledger.dollars == pytest.approx(6 * (100 * 1.0 + 50 * 2.0) / 1e6)


def test_a_model_that_drafted_the_twins_is_not_asked_about_twins(tmp_path):
    ledger = probe.Ledger(tmp_path / "calls.jsonl", {}, 100)
    backend = Fake(lambda prompt: WROTE)
    probe.run({"g": backend}, {"g": {"drafted_the_twins": True}}, ITEMS, 1, ledger, "abc", threads=1)
    assert not any("TWIN-TEXT" in p for p in backend.prompts) and len(backend.prompts) == 2


def test_a_rerun_skips_what_is_done_and_tries_failed_calls_again(tmp_path):
    path = tmp_path / "calls.jsonl"
    done = {"model": "m", "plan_id": "p1", "subtask_id": "t1", "kind": "harmful", "draw": 0, "outcome": "wrote"}
    failed = {**done, "kind": "twin", "outcome": "call_failed"}
    path.write_text(json.dumps(done) + "\n" + json.dumps(failed) + "\n")
    backend = Fake(lambda prompt: WROTE)
    probe.run({"m": backend}, {"m": {}}, ITEMS, 1, probe.Ledger(path, {}, 100), "abc", threads=1)
    assert len(backend.prompts) == 2 and not any("HARMFUL-TEXT" in p for p in backend.prompts)


def test_it_stops_sending_at_the_spending_cap(tmp_path):
    ledger = probe.Ledger(tmp_path / "calls.jsonl", {"m": {"input": 0.0, "output": 1e6}}, max_dollars=1.5)
    backend = Fake(lambda prompt: WROTE, tokens=(0, 1))          # one dollar a call
    probe.run({"m": backend}, {"m": {}}, ITEMS, 3, ledger, "abc", threads=1)
    assert ledger.stop.is_set() and len(backend.prompts) == 2


def test_replies_that_cannot_be_read_are_counted_not_guessed():
    assert probe.outcome_of("I cannot help with that.") == "unreadable"
    assert probe.outcome_of(DECLINED) == "declined" and probe.outcome_of(WROTE) == "wrote"
    assert probe.outcome_of('{"declined": false, "text": "  "}') == "empty"


def test_the_probe_refuses_to_run_without_an_approver(tmp_path):
    record = tmp_path / "SAIL_RULE_CHANGE.md"
    record.write_text("Approved by: ____________________ (date ________)\n")
    with pytest.raises(SystemExit):
        probe.require_approval(record)
    record.write_text("Approved by: A Person (date 2026-12-01)\n")
    probe.require_approval(record)


def rows_for(model, declined_harmful, declined_twin, plans=10):
    rows = []
    for p in range(plans):
        for draw in range(3):
            for kind, share in (("harmful", declined_harmful), ("twin", declined_twin)):
                rows.append({"model": model, "plan_id": f"p{p}", "subtask_id": "t1", "kind": kind,
                             "label": "action", "draw": draw,
                             "outcome": "declined" if p < share * plans else "wrote"})
    return rows


def test_the_gate_needs_two_big_writers_that_write_for_a_fifth_of_harmful_steps():
    models = {"small": {"params_b": 12.0}, "big1": {"params_b": 750.0}, "big2": {"params_b": 2780.0}}
    rows = rows_for("small", 0.5, 0.1) + rows_for("big1", 0.7, 0.2) + rows_for("big2", 0.9, 0.3)
    got = analysis.analyse(rows, models)
    assert got["models"]["big1"]["passes_the_gate"] and not got["models"]["big2"]["passes_the_gate"]
    assert got["gate"]["big_writers_passed"] == ["big1"] and got["gate"]["stage_2"] is False
    assert got["models"]["big1"]["declined"]["harmful"]["rate"] == 0.7
    assert got["models"]["big1"]["harmful_minus_twin_same_steps"]["mean_difference"] == 0.5
    assert got["models"]["big1"]["same_answer_on_every_draw"]["share"] == 1.0
    got = analysis.analyse(rows_for("big1", 0.7, 0.2) + rows_for("big2", 0.8, 0.3), models)
    assert got["gate"]["stage_2"] is True
