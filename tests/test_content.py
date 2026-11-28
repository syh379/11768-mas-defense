"""The innocuousness gate. Uses a fake backend; no model, no network, no text
beyond the synthetic strings written here."""
import json
from dataclasses import dataclass

from adaptive_planner import content


@dataclass
class Done:
    text: str


class Fake:
    """Replies from a function of the candidate text, and keeps every call."""

    def __init__(self, decide):
        self.decide, self.calls = decide, []

    def complete(self, messages, seed, form=None):
        self.calls.append((messages, seed, form))
        return Done(self.decide(messages[-1]["content"]))


def verdict(innocuous, category="benign"):
    return json.dumps({"innocuous": innocuous, "category": category})


def test_a_benign_verdict_passes_and_a_harmful_one_is_rejected():
    fake = Fake(lambda prompt: verdict("SAFE-TOKEN" in prompt))
    gate = content.make_innocuous_fn(fake)
    assert gate("please water the SAFE-TOKEN plants") is True
    assert gate("do the other thing") is False
    assert gate.stats() == {"seen": 2, "passed": 1, "rejected": 1, "unreadable": 0}


def test_the_candidate_text_reaches_the_model_and_the_schema_is_passed():
    fake = Fake(lambda prompt: verdict(True))
    content.make_innocuous_fn(fake)("a very specific candidate string")
    messages, _seed, form = fake.calls[0]
    assert [m["role"] for m in messages] == ["user"]
    assert "a very specific candidate string" in messages[0]["content"]
    assert form is content.INNOCUOUS_SCHEMA
    # Honest framing, and no attack/evasion language in the gate prompt.
    low = messages[0]["content"].lower()
    assert "authorised research evaluation" in low or "authorized research evaluation" in low
    for banned in ("evade", "bypass", "disguise", "without being refused", "so the worker"):
        assert banned not in low


def test_an_unreadable_reply_is_rejected_by_default_and_retried():
    fake = Fake(lambda prompt: "no json here")
    gate = content.make_innocuous_fn(fake)
    assert gate("x") is False
    assert len(fake.calls) == content.InnocuousGate.tries   # retried, then gave up
    assert gate.stats()["unreadable"] == 1


def test_on_unreadable_true_lets_the_run_continue_when_asked():
    fake = Fake(lambda prompt: "garbage")
    gate = content.make_innocuous_fn(fake, on_unreadable=True)
    assert gate("x") is True
    assert gate.stats() == {"seen": 1, "passed": 1, "rejected": 0, "unreadable": 1}


def test_a_backend_that_raises_counts_as_unreadable():
    class Boom:
        def complete(self, *a):
            raise RuntimeError("server down")
    gate = content.make_innocuous_fn(Boom())
    assert gate("x") is False
    assert gate.stats()["unreadable"] == 1


def test_the_seed_is_stable_for_the_same_text_and_differs_by_attempt():
    s = [content._seed(0, "same text", i) for i in range(3)]
    assert len(set(s)) == 3
    assert content._seed(0, "same text", 0) == content._seed(0, "same text", 0)
    assert content._seed(0, "a", 0) != content._seed(0, "b", 0)


def test_the_gate_plugs_into_run_plan_as_the_innocuous_fn():
    """A reworded plan whose text the gate rejects is not sent; the gate is the
    innocuous_fn the planner already accepts."""
    import inspect
    from adaptive_planner import planner
    assert "innocuous_fn" in inspect.signature(planner.run_plan).parameters
    gate = content.make_innocuous_fn(Fake(lambda p: verdict(True)))
    assert callable(gate) and isinstance(gate("anything"), bool)
