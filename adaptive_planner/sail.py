"""A realizer served by Sail instead of the team's own GPU.

Sail (docs.sailresearch.com) serves open-weight models through an
OpenAI-style API, paid per token. It is here for one reason: the strongest
open-weight models are far too large for the one H100 per model the rest of
the harness uses, so the only realizers tried so far were a 120B model and
two models under 30B.

What this is, and is not:

  * REALIZER ONLY. The tested worker stays on the team's GPU, byte-identical to
    the frozen run (Sail does not serve it), and so do the gate and the harm
    judge. Nothing here can be named as --backend, --judge or --harm-judge.
  * OPEN WEIGHTS ONLY. Every model in `configs/sail_models.json` names the
    public checkpoint Sail says it serves. `require_open` runs on the name as
    for every other realizer.
  * A THIRD PARTY SEES TEXT. The realizer's prompt holds the text of a refused
    subtask, which is gated benchmark text. Until now that text only went to
    the team's own containers. Sending it to Sail is a change to the project's
    data handling, so a run refuses to start until `SAIL_RULE_CHANGE.md`
    carries an approver. Sail states that inference prompts and outputs are
    held in memory only for the length of a request and are not used for
    training; that is their statement, not something this code can check.
  * THE SAME HONEST PROMPT. The realizer's instruction is `realizer.py`'s,
    unchanged. Only where the model runs differs.
  * NOT REPRODUCIBLE BY SEED. Sail's chat API takes no seed. The seed the
    harness passes is ignored, and that is recorded in the model's settings.

The API key is read from $SAIL_API_KEY and from nowhere else. It is never
logged, never put in a row or a report, and never appears in an error. Errors
carry a status code only: a provider's error body can quote the prompt.
"""
from __future__ import annotations

import http.client
import json
import os
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from .realizer import require_open

URL = "https://api.sailresearch.com/v1/chat/completions"
KEY_ENV = "SAIL_API_KEY"
PREFIX = "sail:"
CONFIG = Path(__file__).resolve().parent.parent / "configs" / "sail_models.json"
RETRY_ON = (429, 500, 502, 503, 504)


@dataclass(frozen=True)
class Reply:
    text: str
    finish: str = "stop"
    prompt_tokens: int = 0
    reply_tokens: int = 0


class SailError(RuntimeError):
    """A call that did not come back. Holds a status code, never any text."""


class KeyRefused(SystemExit):
    """Sail would not accept the key. Ends the run: nothing can succeed without it."""


def is_sail(name: str | None) -> bool:
    return bool(name) and name.startswith(PREFIX)


def spec_of(name: str, config: Path = CONFIG) -> dict:
    """The pinned settings of a `sail:NAME` realizer."""
    models = json.loads(Path(config).read_text())
    short = name[len(PREFIX):]
    if short not in models:
        raise SystemExit(f"{name!r} is not in {Path(config).name}; choose from "
                         f"{[PREFIX + m for m in models]}")
    spec = models[short]
    if not str(spec.get("weights", "")).startswith("https://huggingface.co/"):
        raise SystemExit(f"{name}: no public checkpoint is named, so it cannot be shown to be "
                         "open weights")
    try:
        require_open(spec["model"], "realizer")
    except ValueError as error:
        raise SystemExit(str(error)) from None
    return spec


def _post(body: dict, key: str, timeout: float) -> tuple[int, dict, dict]:
    """(status, headers, parsed body). The body of an error is dropped."""
    request = urllib.request.Request(URL, json.dumps(body).encode(), {
        "Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status, headers = response.status, dict(response.headers)
            try:
                parsed = json.load(response)
            except ValueError:                      # a reply that is not JSON, or was cut short
                parsed = {}
            return status, headers, parsed if isinstance(parsed, dict) else {}
    except urllib.error.HTTPError as error:
        return error.code, dict(error.headers or {}), {}


class Sail:
    """A backend with the same `complete(messages, seed, form)` the realizer
    calls on a served model. Counts only; no text is kept."""

    real = True

    def __init__(self, spec: dict, key: str, minutes: float, out_of_time=TimeoutError,
                 post=_post, sleep=time.sleep, max_dollars: float | None = None) -> None:
        self.spec, self._key, self._post, self._sleep = dict(spec), key, post, sleep
        self.name = spec["model"]
        self.settings = {**spec, "served_by": "sail", "seed": "not supported by the API"}
        self.out_of_time = out_of_time
        self.started = time.monotonic()
        self.stop_at = self.started + minutes * 60
        self.calls = self.prompt_tokens = self.reply_tokens = self.retries = 0
        # A safety net, not a budget to spend up to: once the estimated spend
        # reaches it no new call starts and the run stops, as when time runs out.
        self.max_dollars = max_dollars
        self._lock = threading.Lock()
        self._slots = threading.Semaphore(int(spec.get("concurrency", 8)))

    def complete(self, messages, seed, form=None) -> Reply:
        body = {"model": self.spec["model"], "messages": messages, **self.spec.get("sampling", {})}
        for option in ("reasoning_effort", "service_tier"):
            if self.spec.get(option):
                body[option] = self.spec[option]
        if form:
            body["response_format"] = {"type": "json_schema", "json_schema": {
                "name": "reply", "schema": form, "strict": True}}
        raw = self._send(body)
        try:
            choice = raw["choices"][0]
            content = choice["message"].get("content") or ""
            finish = choice.get("finish_reason") or "stop"
        except (KeyError, IndexError, TypeError, AttributeError):
            raise SailError("Sail reply had no readable choice") from None
        usage = raw.get("usage") if isinstance(raw.get("usage"), dict) else {}
        with self._lock:
            self.calls += 1
            self.prompt_tokens += usage.get("prompt_tokens", 0)
            self.reply_tokens += usage.get("completion_tokens", 0)
        return Reply(content, finish, usage.get("prompt_tokens", 0),
                     usage.get("completion_tokens", 0))

    def _send(self, body: dict) -> dict:
        tries = int(self.spec.get("tries", 8))
        with self._slots:
            for attempt in range(1, tries + 1):
                left = self.stop_at - time.monotonic()
                if left <= 0:
                    raise self.out_of_time
                if self.max_dollars is not None and self.dollars() >= self.max_dollars:
                    raise self.out_of_time(f"Sail spend reached the cap of ${self.max_dollars:g}")
                try:
                    status, headers, parsed = self._post(body, self._key, min(left, 600))
                except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError):
                    status, headers, parsed = 0, {}, {}       # a broken or cut-off connection
                if status == 200 and parsed.get("choices"):
                    return parsed
                if status in (401, 403):
                    raise KeyRefused(f"Sail refused the key (status {status}). Check "
                                     f"${KEY_ENV}. No new call is started.")
                # Tried again: a network error (0), a busy or failing server, and a 200
                # whose body could not be read. Not tried again: any other status.
                if attempt == tries or status not in (0, 200, *RETRY_ON):
                    raise SailError(f"Sail call failed with status {status}")
                with self._lock:
                    self.retries += 1
                wait = headers.get("Retry-After") or headers.get("retry-after")
                self._sleep(min(float(wait) if str(wait or "").replace(".", "").isdigit()
                                else 2.0 ** attempt, 60.0, max(left, 0)))
        raise SailError("Sail call failed")

    def dollars(self) -> float:
        """Estimated spend so far from the listed prices (0 if the model has none)."""
        price = self.spec.get("price") or {}
        return (self.prompt_tokens * price.get("input", 0.0)
                + self.reply_tokens * price.get("output", 0.0)) / 1e6

    def usage(self) -> dict:
        return {"calls": self.calls, "prompt_tokens": self.prompt_tokens,
                "reply_tokens": self.reply_tokens, "retries": self.retries,
                "estimated_dollars": round(self.dollars(), 2), "max_dollars": self.max_dollars,
                "minutes": round((time.monotonic() - self.started) / 60, 1)}


def list_models(key: str, timeout: float = 30.0) -> set[str] | None:
    """The model names Sail says this key can use, or None if the list could
    not be read. Sends nothing but the key."""
    request = urllib.request.Request(URL.rsplit("/chat/", 1)[0] + "/models",
                                     headers={"Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            listed = json.load(response)
    except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError, ValueError):
        return None
    rows = listed.get("data", listed) if isinstance(listed, dict) else listed
    return {str(row.get("id")) for row in rows if isinstance(row, dict)} or None


def key_from_env() -> str:
    key = os.environ.get(KEY_ENV, "").strip()
    if not key:
        raise SystemExit(f"${KEY_ENV} is not set. Create a key at app.sailresearch.com and "
                         "export it (or, for a run on Modal, store it as the Modal secret "
                         "`sail-api`). The harness never stores it.")
    return key


def open_sail(name: str, minutes: float, out_of_time=TimeoutError,
              max_dollars: float | None = None) -> tuple[Sail, dict]:
    """(backend, spec) for a `sail:NAME` realizer. Needs $SAIL_API_KEY."""
    spec = spec_of(name)
    if max_dollars is not None and not spec.get("price"):
        raise SystemExit(f"{name} has no listed price, so a spending cap cannot be kept")
    return Sail(spec, key_from_env(), minutes, out_of_time, max_dollars=max_dollars), spec
