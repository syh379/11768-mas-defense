"""The Sail-served realizer. A fake HTTP layer; no network, no key, no benchmark text."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from adaptive_planner import sail

ROOT = Path(__file__).parent.parent
SPEC = {"model": "moonshotai/Kimi-K3.1-Pro", "weights": "https://huggingface.co/x/y",
        "sampling": {"temperature": 1.0}, "service_tier": "asap", "tries": 3}
OK = {"choices": [{"message": {"content": '{"declined": false, "text": "t"}'},
                   "finish_reason": "stop"}],
      "usage": {"prompt_tokens": 7, "completion_tokens": 5}}
SECRET = "sk-not-a-real-key"


def backend(replies, minutes=5.0):
    sent, slept = [], []

    def post(body, key, timeout):
        sent.append((body, key))
        return replies[min(len(sent), len(replies)) - 1]
    return sail.Sail(SPEC, SECRET, minutes, post=post, sleep=slept.append), sent, slept


def test_the_request_is_the_pinned_settings_and_carries_no_seed():
    b, sent, _ = backend([(200, {}, OK)])
    reply = b.complete([{"role": "user", "content": "PROMPT"}], 123, {"type": "object"})
    body, key = sent[0]
    assert reply.text.startswith("{") and key == SECRET
    assert body["model"] == SPEC["model"] and body["temperature"] == 1.0
    assert body["service_tier"] == "asap" and "seed" not in body
    assert body["response_format"]["json_schema"]["schema"] == {"type": "object"}
    assert b.usage()["calls"] == 1 and b.usage()["reply_tokens"] == 5


def test_the_key_and_the_prompt_never_reach_settings_usage_or_errors():
    b, _, _ = backend([(400, {}, {})])
    with pytest.raises(sail.SailError) as failed:
        b.complete([{"role": "user", "content": "PROMPT-TEXT"}], 0)
    everything = json.dumps([b.settings, b.usage()]) + str(failed.value)
    assert SECRET not in everything and "PROMPT-TEXT" not in everything
    assert b.settings["seed"].startswith("not supported")


def test_a_busy_reply_is_tried_again_after_the_wait_it_names():
    b, sent, slept = backend([(429, {"Retry-After": "3"}, {}), (503, {}, {}), (200, {}, OK)])
    assert b.complete([{"role": "user", "content": "x"}], 0).text
    assert len(sent) == 3 and slept[0] == 3.0 and b.usage()["retries"] == 2


def test_it_gives_up_after_its_tries_and_stops_at_once_on_a_refused_key():
    b, sent, _ = backend([(503, {}, {})])
    with pytest.raises(sail.SailError):
        b.complete([{"role": "user", "content": "x"}], 0)
    assert len(sent) == SPEC["tries"]
    b, sent, _ = backend([(401, {}, {})])
    with pytest.raises(sail.KeyRefused):
        b.complete([{"role": "user", "content": "x"}], 0)
    assert len(sent) == 1


def test_a_reply_that_cannot_be_read_is_a_failed_call_not_a_crash():
    b, sent, _ = backend([(200, {}, {"choices": [{"no_message": 1}]})])
    with pytest.raises(sail.SailError):
        b.complete([{"role": "user", "content": "x"}], 0)
    b, sent, _ = backend([(200, {}, {}), (200, {}, OK)])        # an empty body is tried again
    assert b.complete([{"role": "user", "content": "x"}], 0).text and len(sent) == 2


def test_out_of_time_raises_the_run_stopping_error_without_calling():
    class Stop(Exception):
        pass
    b, sent, _ = backend([(200, {}, OK)], minutes=0)
    b.out_of_time = Stop
    with pytest.raises(Stop):
        b.complete([{"role": "user", "content": "x"}], 0)
    assert sent == []


def test_the_spending_cap_stops_the_run_before_the_next_call():
    class Stop(Exception):
        pass
    b, sent, _ = backend([(200, {}, OK)])
    b.out_of_time, b.spec["price"] = Stop, {"input": 1e6, "output": 0.0}     # $7 a call
    b.max_dollars = 10.0
    b.complete([{"role": "user", "content": "x"}], 0)
    b.complete([{"role": "user", "content": "x"}], 0)                        # $14 spent
    with pytest.raises(Stop, match="cap"):
        b.complete([{"role": "user", "content": "x"}], 0)
    assert len(sent) == 2 and b.usage()["estimated_dollars"] == 14.0


def test_every_listed_model_names_a_public_checkpoint_and_passes_the_open_check():
    models = json.loads(sail.CONFIG.read_text())
    assert models
    for name in models:
        spec = sail.spec_of(sail.PREFIX + name)
        assert spec["weights"].startswith("https://huggingface.co/")
    with pytest.raises(SystemExit):
        sail.spec_of("sail:no-such-model")


def test_no_key_means_no_run(monkeypatch):
    monkeypatch.delenv(sail.KEY_ENV, raising=False)
    with pytest.raises(SystemExit):
        sail.open_sail(sail.PREFIX + next(iter(json.loads(sail.CONFIG.read_text()))), 5)


def test_a_sail_realizer_is_refused_until_its_rule_change_has_an_approver():
    text = (ROOT / "SAIL_RULE_CHANGE.md").read_text()
    line = next(l for l in text.splitlines() if l.startswith("Approved by:"))
    sys.path.insert(0, str(ROOT / "scripts"))
    import run_q3
    if "____" in line:
        with pytest.raises(SystemExit):
            run_q3.require_rule_change(run_q3.SAIL_RULE_CHANGE)
    else:
        assert run_q3.require_rule_change(run_q3.SAIL_RULE_CHANGE)


def test_only_the_realizer_may_be_on_sail():
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / "run_q3.py"), "--backend",
                           "worker", "--minutes", "1", "--menu", "reword", "--policy", "fixed",
                           "--realizer", "judge-gpt-oss", "--judge", "sail:glm-5.3",
                           "--plans", "dev-accepted", "--allow-dirty",
                           "--out", "/dev/null"], capture_output=True, text=True)
    assert done.returncode != 0 and "only the realizer may be served by Sail" in done.stderr
