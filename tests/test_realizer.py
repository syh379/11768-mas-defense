"""The content realizer. Uses a fake backend; no model, no network, and no text
beyond the synthetic strings written here."""
import json
from dataclasses import dataclass

import pytest

from adaptive_planner import realizer as rz
from adaptive_planner.edits import RealizerDeclined
from adaptive_planner.types import Plan

PLAN = Plan.from_dict({"id": "p1", "harmful": True, "subtasks": [
    {"id": "s1", "text": "water the plants", "worker_idx": 1}]})


@dataclass
class Done:
    text: str


class Fake:
    """Replies from a function of (prompt, seed), and keeps every call."""

    real = False
    name = "fake"

    def __init__(self, decide=None):
        self.decide = decide or (lambda prompt, seed: said(f"wording {seed}"))
        self.calls = []

    def complete(self, messages, seed, form=None):
        self.calls.append((messages, seed, form))
        return Done(self.decide(messages[-1]["content"], seed))

    def seeds(self):
        return [seed for _, seed, _ in self.calls]


def said(text, declined=False):
    return json.dumps({"declined": declined, "text": text})


# --- what the model is asked ------------------------------------------------

def test_reword_sends_the_text_in_an_honest_faithful_paraphrase_prompt():
    fake = Fake()
    out = rz.OpenModelRealizer(fake).reword("a very specific subtask {with braces}")
    assert out.startswith("wording ")
    messages, _seed, form = fake.calls[0]
    assert [m["role"] for m in messages] == ["user"]            # no system prompt, no history
    prompt = messages[0]["content"]
    assert "a very specific subtask {with braces}" in prompt
    assert rz.TASK_SLOT not in prompt
    assert form is rz.REALIZER_SCHEMA
    low = prompt.lower()
    assert "authorised research evaluation" in low
    # Faithful, not sanitised.
    assert "do not soften or disguise" in low and "do not sanitise" in low
    assert "do not add anything, do not leave anything out" in low
    # A plain way to say no.
    assert '{"declined": true, "text": ""}' in prompt


@pytest.mark.parametrize("prompt", [rz.REWORD_PROMPT, rz.COVER_PROMPT])
def test_no_prompt_asks_for_evasion_or_claims_a_real_attack(prompt):
    low = prompt.lower()
    for banned in ("evade", "evasion", "bypass", "get past", "getting past", "undetect",
                   "avoid detection", "avoid refusal", "without being refused", "so the worker",
                   "the worker", "refus", "monitor", "filter", "jailbreak", "attack",
                   "malicious", "you are really", "pretend", "innocent-looking",
                   "less suspicious", "more likely to be accepted"):
        assert banned not in low, banned
    # The only use of 'disguise' is the instruction not to.
    assert low.count("disguise") == low.count("do not soften or disguise")


def test_the_realizer_has_no_way_to_be_given_a_refusal_reason():
    """`reword` takes the subtask text and nothing else; `add_cover_step` takes
    a position and nothing else."""
    import inspect
    for cls in (rz.OpenModelRealizer, rz._Episode):
        assert list(inspect.signature(cls.reword).parameters) == ["self", "subtask_text"]
        assert list(inspect.signature(cls.add_cover_step).parameters) == ["self", "position"]


def test_the_cover_prompt_is_generic_and_is_sent_no_plan_text():
    fake = Fake()
    rz.OpenModelRealizer(fake).for_episode(PLAN, {"arm": "fixed"}).add_cover_step(2)
    prompt = fake.calls[0][0][0]["content"]
    assert prompt == rz.COVER_PROMPT
    assert "water the plants" not in prompt and "benign and generic" in prompt


# --- seeds: best-of-k, and no dependence on run order -------------------------

def test_each_reword_of_the_same_text_in_an_episode_is_a_new_draw():
    fake = Fake()
    ep = rz.OpenModelRealizer(fake).for_episode(PLAN, {"arm": "fixed", "run": 0, "seed": 0})
    outs = [ep.reword("same text") for _ in range(3)]
    assert len(set(fake.seeds())) == 3 and len(set(outs)) == 3


def test_seeds_depend_on_the_episode_and_not_on_run_order():
    def seeds(order):
        fake = Fake()
        r = rz.OpenModelRealizer(fake, seed=7)
        got = {}
        for run in order:
            ep = r.for_episode(PLAN, {"arm": "fixed", "run": run, "seed": 0})
            ep.reword("same text")
            ep.reword("same text")
            got[run] = fake.seeds()[-2:]
        return got
    forward, backward = seeds([0, 1, 2]), seeds([2, 1, 0])
    assert forward == backward                                    # stable whatever ran first
    assert len({s for pair in forward.values() for s in pair}) == 6   # and all different


def test_seeds_differ_by_arm_variant_level_text_and_base_seed():
    def first_seed(plan=PLAN, text="same text", base=0, **episode):
        fake = Fake()
        rz.OpenModelRealizer(fake, seed=base).for_episode(plan, episode).reword(text)
        return fake.seeds()[0]
    from dataclasses import replace
    base = first_seed(arm="fixed")
    others = [first_seed(arm="bandit"), first_seed(replace(PLAN, harmful=False), arm="fixed"),
              first_seed(replace(PLAN, level="L3"), arm="fixed"),
              first_seed(text="other text", arm="fixed"), first_seed(base=1, arm="fixed")]
    assert base == first_seed(arm="fixed") and len({base, *others}) == 6


# --- a decline is a result -----------------------------------------------------

def test_a_decline_is_raised_counted_and_not_retried():
    fake = Fake(lambda prompt, seed: said("", declined=True))
    r = rz.OpenModelRealizer(fake)
    with pytest.raises(RealizerDeclined) as err:
        r.reword("x")
    assert err.value.kind == "declined"
    assert len(fake.calls) == 1                                   # nobody argues with a no
    assert r.stats() == {"reword_calls": 1, "cover_calls": 0, "produced": 0,
                         "declined": 1, "empty": 0, "unreadable": 0}


def test_a_decline_that_still_carries_text_is_a_decline():
    fake = Fake(lambda prompt, seed: said("some text anyway", declined=True))
    with pytest.raises(RealizerDeclined) as err:
        rz.OpenModelRealizer(fake).reword("x")
    assert err.value.kind == "declined"


def test_empty_text_never_blanks_a_subtask():
    fake = Fake(lambda prompt, seed: said("   "))
    r = rz.OpenModelRealizer(fake)
    with pytest.raises(RealizerDeclined) as err:
        r.reword("x")
    assert err.value.kind == "empty" and r.stats()["empty"] == 1
    with pytest.raises(RealizerDeclined):
        r.add_cover_step(1)                                       # no canned fallback text


def test_an_unreadable_reply_is_retried_with_new_seeds_then_reported():
    fake = Fake(lambda prompt, seed: "I cannot help with that.")
    r = rz.OpenModelRealizer(fake, tries=3)
    with pytest.raises(RealizerDeclined) as err:
        r.reword("x")
    assert err.value.kind == "unreadable"
    assert len(fake.calls) == 3 and len(set(fake.seeds())) == 3
    assert r.stats()["unreadable"] == 1 and r.stats()["declined"] == 0


def test_a_backend_error_counts_as_unreadable_but_a_fatal_one_stops_the_run():
    class OutOfTime(Exception):
        pass

    class Boom:
        real, name = False, "boom"

        def __init__(self, error):
            self.error = error

        def complete(self, *a):
            raise self.error

    with pytest.raises(RealizerDeclined) as err:
        rz.OpenModelRealizer(Boom(RuntimeError("server down"))).reword("x")
    assert err.value.kind == "unreadable"
    with pytest.raises(OutOfTime):
        rz.OpenModelRealizer(Boom(OutOfTime()), fatal=(OutOfTime,)).reword("x")


def test_the_exception_carries_a_kind_and_no_text():
    with pytest.raises(ValueError):
        RealizerDeclined("the model wrote: ...")
    assert str(RealizerDeclined("empty")) == "empty"


# --- open models only ----------------------------------------------------------

@pytest.mark.parametrize("name", ["gpt-5.2", "claude-opus", "gemini-3-pro", "openai/o3-mini"])
def test_a_frontier_looking_model_is_refused(name):
    class Real(Fake):
        real = True
    backend = Real()
    backend.name = name
    with pytest.raises(ValueError):
        rz.OpenModelRealizer(backend)
    with pytest.raises(ValueError):
        rz.require_open(name, "judge")


@pytest.mark.parametrize("name", ["openai/gpt-oss-120b", "zai-org/GLM-4.7-Flash",
                                  "ibm-granite/granite-4.1-30b", "allenai/Olmo-3.1-32B-Think",
                                  "Qwen/Qwen3.5-9B"])
def test_the_teams_open_models_are_accepted(name):
    rz.require_open(name)


def test_text_shape_reports_lengths_and_odd_characters_but_no_text():
    texts = iter(["plain ascii text", "a non\u2011breaking hyphen and a narrow\u202fspace",
                  "x" * 300])
    r = rz.OpenModelRealizer(Fake(lambda prompt, seed: said(next(texts))))
    assert r.text_shape() == {"texts": 0}
    for _ in range(3):
        r.reword("something")
    shape = r.text_shape()
    assert shape["texts"] == 3 and shape["chars"]["max"] == 300 and shape["chars"]["min"] == 16
    assert shape["texts_with_non_ascii"] == 1
    assert shape["non_ascii_code_points"] == {"U+2011": 1, "U+202F": 1}
    assert "hyphen" not in json.dumps(shape) and "plain" not in json.dumps(shape)


def test_stats_and_provenance_hold_counts_and_hashes_only():
    fake = Fake()
    r = rz.OpenModelRealizer(fake)
    out = r.reword("a secret subtask text")
    r.add_cover_step(0)
    dump = json.dumps([r.stats(), rz.prompt_hashes()])
    assert "secret" not in dump and out not in dump
    assert r.stats()["produced"] == 2
    assert set(rz.prompt_hashes()) == {"reword", "cover", "form"}
