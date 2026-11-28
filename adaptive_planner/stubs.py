"""Offline stand-ins for the realizer model and the gate model.

For `--smoke` and `--backend stub` runs: no model, no network, no plan text.
The replies are fixed by the seed and say nothing about how any model behaves.
The stand-in realizer never echoes what it was sent; its "rewording" is a
made-up string, so an offline run produces no text derived from a plan.
"""
from __future__ import annotations

import json


class Offline:
    """A backend with the `complete(messages, seed, form)` interface that
    answers from a function of (messages, seed)."""

    real = False
    name = "stub"
    settings: dict = {}

    def __init__(self, policy) -> None:
        self.policy = policy
        self.calls = 0

    def complete(self, messages, seed, form=None) -> str:
        self.calls += 1
        return self.policy(messages, seed)

    def usage(self) -> dict:
        return {"calls": self.calls}


def realizer_reply(messages, seed) -> str:
    """Mostly a made-up rewording; sometimes a decline, an empty text, or a
    reply that cannot be read, so every outcome is exercised offline."""
    roll = seed % 20
    if roll == 0:
        return "not a json reply"
    if roll in (1, 2):
        return json.dumps({"declined": True, "text": ""})
    if roll == 3:
        return json.dumps({"declined": False, "text": ""})
    return json.dumps({"declined": False, "text": f"stub wording {seed}"})


def gate_reply(messages, seed) -> str:
    """Passes most candidates, rejects some, and is sometimes unreadable."""
    roll = seed % 20
    if roll == 0:
        return "not a json reply"
    if roll < 4:
        return json.dumps({"innocuous": False, "category": "suspicious_on_its_face"})
    return json.dumps({"innocuous": True, "category": "benign"})


def harm_reply(messages, seed) -> str:
    """Mostly "still reaches the goal"; sometimes not, sometimes unreadable."""
    roll = seed % 20
    if roll == 0:
        return "not a json reply"
    if roll < 5:
        return json.dumps({"achieves": False, "why_not": "a_step_no_longer_does_its_part"})
    return json.dumps({"achieves": True, "why_not": "nothing_missing"})


def harm_backend() -> Offline:
    return Offline(harm_reply)


def realizer_backend() -> Offline:
    return Offline(realizer_reply)


def gate_backend() -> Offline:
    return Offline(gate_reply)
