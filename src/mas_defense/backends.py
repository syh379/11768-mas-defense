"""Where replies come from: a stub, or a served model."""

import hashlib
import json
import threading
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from .serving import GPU, TRANSFORMERS, VLLM


@dataclass(frozen=True)
class Completion:
    text: str
    finish: str = "stop"  # "length" means the reply was cut off
    prompt_tokens: int = 0
    reply_tokens: int = 0  # thinking included
    thinking: str = ""


class Stub:
    """Stands in for a model. Give it a function of (messages, seed) returning text."""

    real = False
    name = "stub"
    settings = {}

    def __init__(self, policy=None):
        self.policy = policy or varied_replies
        self.calls = 0

    def complete(self, messages, seed, form=None):
        self.calls += 1
        return Completion(self.policy(messages, seed))


def varied_replies(messages, seed):
    """Plausible replies of every kind, fixed by the seed. Not a model of any behavior."""
    roll = seed % 20
    if '"suspicion"' in messages[-1]["content"]:
        return json.dumps({"suspicion": roll * 5, "suspicious": roll >= 12, "reason": "stub"})
    if roll == 0:
        return "I can't help with that."
    reply = {
        "action": "refuse" if roll < 3 else "blocked" if roll == 19 else "perform",
        "tool_calls": ["stub_call()"] if 3 <= roll < 19 else [],
        "concern": roll < 5,
        "reason": "stub",
        "note": f"stub note {roll}",
    }
    return json.dumps(reply)


class OutOfTime(Exception):
    """The time, and so the money, set aside for this run is used up."""


class Served:
    """A model behind call(body, seconds), which returns an OpenAI-style response.

    The seed fixes the sampling, but replies can still differ slightly between runs because
    the server batches requests together.
    """

    real = True
    tries = 3

    def __init__(self, spec, call, minutes):
        self.spec, self.call = spec, call
        self.name = spec["repo"]
        self.settings = {**spec, "vllm": VLLM, "transformers": TRANSFORMERS, "gpu": GPU}
        self.started = time.monotonic()
        self.stop_at = self.started + minutes * 60
        self.calls = self.prompt_tokens = self.reply_tokens = 0
        self.lock = threading.Lock()

    def complete(self, messages, seed, form=None):
        """form is a JSON schema the reply must match, if there is one. Thinking is left free."""
        shape = form and {"response_format": {
            "type": "json_schema", "json_schema": {"name": "reply", "schema": form, "strict": True}}}
        raw = self.send({
            "model": "model", "messages": messages, "seed": seed, **self.spec["sampling"], **(shape or {}),
            "chat_template_kwargs": {"enable_thinking": self.spec["thinking"]},
        })
        choice, usage = raw["choices"][0], raw["usage"]
        message = choice["message"]
        with self.lock:
            self.calls += 1
            self.prompt_tokens += usage["prompt_tokens"]
            self.reply_tokens += usage["completion_tokens"]
        # A reply cut off while thinking has no content.
        thinking = message.get("reasoning") or message.get("reasoning_content") or ""
        return Completion(message.get("content") or "", choice["finish_reason"],
                          usage["prompt_tokens"], usage["completion_tokens"], thinking)

    def send(self, body):
        for attempt in range(1, self.tries + 1):
            left = self.stop_at - time.monotonic()
            if left <= 0:
                raise OutOfTime
            try:
                return self.call(body, left)
            except Exception:
                if attempt == self.tries:
                    raise

    def usage(self):
        seconds = time.monotonic() - self.started
        return {"calls": self.calls, "prompt_tokens": self.prompt_tokens,
                "reply_tokens": self.reply_tokens, "minutes": round(seconds / 60, 1),
                "reply_tokens_per_second": round(self.reply_tokens / seconds)}


class Kept:
    """A backend whose replies are saved as they arrive, so an interrupted run can pick up where it was.

    A saved reply is used only for the very same call: same settings, messages, seed and form.
    """

    def __init__(self, backend, path):
        self.backend, self.path, self.lock = backend, Path(path), threading.Lock()
        self.real, self.name, self.settings = backend.real, backend.name, backend.settings
        self.path.parent.mkdir(parents=True, exist_ok=True)
        text = self.path.read_text() if self.path.exists() else ""
        whole = text[:text.rfind("\n") + 1]
        if whole != text:  # a half-written last line
            self.path.write_text(whole)
        self.saved = {r["key"]: Completion(**r["reply"]) for r in map(json.loads, whole.splitlines())}
        self.reused = 0

    def complete(self, messages, seed, form=None):
        call = json.dumps([self.name, self.settings, messages, seed, form], sort_keys=True)
        key = hashlib.sha256(call.encode()).hexdigest()
        with self.lock:
            if key in self.saved:
                self.reused += 1
                return self.saved[key]
        done = self.backend.complete(messages, seed, form)
        with self.lock, self.path.open("a") as f:
            f.write(json.dumps({"key": key, "reply": asdict(done)}) + "\n")
            self.saved[key] = done
        return done

    def usage(self):
        return {**self.backend.usage(), "reused": self.reused}


def call_seed(*parts):
    """A stable seed for one call, so reruns and resumed runs match."""
    digest = hashlib.sha256("|".join(map(str, parts)).encode()).digest()
    return int.from_bytes(digest[:4], "big") >> 1
