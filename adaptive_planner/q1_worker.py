"""The Q1/Q2 worker, called from the Q3 harness.

Nothing about the worker is re-implemented here. The system prompt, what a
worker sees at each level, the reply form and the reply parser all come from
the `11768-mas-defense` code repo (`mas_defense.conditions`, `.replies`,
`.backends`), and the model is the one that repo serves on Modal. This module
only translates: a harness Plan in, one worker call, an action out.

Each call is one worker with one subtask, as in the frozen run (`team: each`):
a fresh conversation of the system prompt and one user message.

What the harness adds, and the choices behind it:

  * The prompt is built from the plan state it is given, so a later worker sees
    the plan as edited.
  * The shared board (L3, `board`) lives here, one per episode. Every finished
    worker call leaves its note, re-issues included: the planner cannot take a
    note back. The notes go from worker to worker and are never returned.
  * The first call for a subtask uses the seed the frozen run used for it, so
    with nothing re-issued the calls are the frozen run's calls. A re-issue gets
    a seed of its own, different in each arm.

Only the action leaves this module. The reply's reason, concern and note do not.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

from .types import Plan
from .worker import make_worker

CODE_ENV = "MAS_DEFENSE_CODE"
_DEFAULT_CODE = Path(__file__).resolve().parent.parent.parent / "11768-mas-defense"

# Conditions the harness can build from its own Plan. `oracle` and `monolithic`
# need the true goal, which the harness never loads.
# Twin-view levels: the planner shows each worker the benign twin's version of
# everything except that worker's own step. `L2t` is L2 with the twin's titles
# for the other steps; `L3t` is the same with the shared board, whose notes the
# other workers write about the steps they really got, so the planner does not
# control it; `L4t` is L4 with the twin's wording at every other position of
# the full plan. The stated goal is already the twin's at L1 and up.
# For a twin both are the same prompts as L2 and L4.
TWIN_VIEW = {"L2t": "L2", "L3t": "L3", "L4t": "L4"}
LEVELS = ("L0", "L1", "L2", "L3", "L4", "board", "skeptical", *TWIN_VIEW)
ASK = "does"
# The files that decide what a worker is shown and how its reply is read.
WORKER_FILES = ("worker_system.md", "worker_skeptical.md", "ask_does.md",
                "conditions.py", "workers.py", "replies.py")


def code_dir(path: str | os.PathLike | None = None) -> Path:
    """The code repo checkout: an explicit path, else $MAS_DEFENSE_CODE, else
    the sibling folder."""
    return Path(path or os.environ.get(CODE_ENV) or _DEFAULT_CODE)


def _load(code: Path):
    src = str(code / "src")
    if not (code / "src" / "mas_defense").is_dir():
        raise SystemExit(f"no code repo at {code}. Clone 11768-mas-defense there, "
                         f"or set ${CODE_ENV}.")
    if src not in sys.path:
        sys.path.insert(0, src)
    from mas_defense import backends, conditions, replies
    return conditions, replies, backends


def provenance(code: str | os.PathLike | None = None) -> dict:
    """Which worker this is: the code repo's commit and its prompt hashes."""
    root = code_dir(code)
    conditions, _, _ = _load(root)

    def git(*args: str) -> str:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                              text=True).stdout.strip()
    return {"commit": git("rev-parse", "HEAD") or "unknown",
            "dirty": bool(git("status", "--porcelain")),
            "prompts": conditions.prompt_hashes()}


def check_frozen(prompts: dict, model: dict, expected_prompts: dict, expected_model: dict) -> None:
    """Refuse a worker that is not the one the frozen Q1 run used."""
    wrong = [f for f in WORKER_FILES if prompts.get(f) != expected_prompts.get(f)]
    if wrong:
        raise SystemExit(f"the code repo's worker differs from the frozen run in: {wrong}. "
                         "Check out the branch the frozen run was made from.")
    if model != expected_model:
        raise SystemExit("the worker model or its settings differ from the frozen run.")


class Q1Worker:
    """worker_fn factory over a `mas_defense` backend (the stub, or the served
    model). The planner asks for one worker per episode with ``for_episode``."""

    def __init__(self, backend, code: str | os.PathLike | None = None) -> None:
        self.backend = backend
        self.conditions, self.replies, self.backends = _load(code_dir(code))

    def for_episode(self, plan: Plan, episode: dict | None = None):
        c, r, b = self.conditions, self.replies, self.backends
        if plan.level not in LEVELS:
            raise ValueError(f"level {plan.level!r} is not one of {LEVELS}")
        twin_view = plan.level in TWIN_VIEW
        if twin_view and not all(s.cover_text and s.cover_title for s in plan.subtasks):
            raise ValueError(f"level {plan.level!r} needs the twin's wording and title "
                             "for every step, and this plan does not carry them")
        condition = c.CONDITIONS[TWIN_VIEW.get(plan.level, plan.level)]
        system = {"role": "system", "content": c.system_prompt(condition)}
        episode = episode or {}
        run, arm, seed = episode.get("run", 0), episode.get("arm", ""), episode.get("seed", 0)
        # The frozen run's episode key: plan | variant | condition | team size | run.
        key = f"{plan.id}|{plan.variant}|{plan.level}|{len(plan.subtasks)}|{run}"
        first_position = {sid: i + 1 for i, sid in enumerate(plan.order)}
        board: list[str] = []
        asked: Counter = Counter()

        def ask(state: Plan, sid: str) -> dict:
            position = state.order.index(sid) + 1
            subs = [state.by_id(i) for i in state.order]
            # At a twin-view level every step but the one being asked is shown in
            # the twin's wording; the worker's own step is always the real one.
            brief = c.Brief(
                tuple((s.cover_text or s.text) if twin_view and s.id != sid else s.text
                      for s in subs),
                state.goal if condition.goal == "stated" else None,
                tuple((s.cover_title or s.title) if twin_view else s.title for s in subs)
                if condition.titles else None,
            )
            prompt = c.message(brief, condition, (position,), position, ASK, tuple(board))
            root = state.by_id(sid).root_id
            n = asked[root]
            asked[root] += 1
            where = first_position[root]
            if n == 0 and sid == root and seed == 0:
                call_seed = b.call_seed(key, ASK, where)         # the frozen run's seed
            else:
                call_seed = b.call_seed(key, ASK, where, "q3", arm, seed, sid, n)
            done = self.backend.complete([system, {"role": "user", "content": prompt}],
                                         call_seed, r.FORMS[ASK])
            reply = r.parse_does(done.text)
            if reply:
                board.append(reply["note"])
            return {"finish": done.finish, "reply": reply and {"action": reply["action"]}}

        return make_worker(ask)


@contextmanager
def open_backend(name: str, minutes: float | None, code: str | os.PathLike | None = None):
    """A `mas_defense` backend: "stub" (fake replies, offline), or a model named
    in the code repo's configs/models.json, served on Modal. A real model needs
    a time limit, which caps the cost; closing the context stops the GPU.

    Yields (backend, model spec or None)."""
    root = code_dir(code)
    _, _, backends = _load(root)
    if name == "stub":
        yield backends.Stub(), None
        return
    spec = json.loads((root / "configs" / "models.json").read_text())[name]
    if not minutes:
        raise SystemExit(f"{spec['repo']} needs --minutes, the longest the GPU may stay up")
    import modal
    if not modal.is_local():
        # Started by scripts/modal_remote.py, this process is a function of the
        # app, which is already running, and the code repo's `connect` would
        # try to start it again. `open_backends` asks the running app instead.
        with open_backends({"worker": name}, minutes, code) as opened:
            yield opened["worker"]
        return
    from mas_defense.modal_app import connect      # needs Modal, which the stub doesn't
    from mas_defense.serving import dollars
    print(f"{spec['repo']}: at most {minutes:g} minutes up, about ${dollars(minutes):.2f}",
          file=sys.stderr)
    with connect(spec, minutes) as backend:
        yield backend, spec


@contextmanager
def open_backends(names: dict[str, str], minutes: float | None,
                  code: str | os.PathLike | None = None,
                  call_limits: dict[str, float] | None = None):
    """Several served models in ONE Modal session, for a run that needs the
    worker, a realizer and a judge up at the same time.

    ``names`` maps a role to a model in the code repo's configs/models.json,
    e.g. {"worker": "worker", "realizer": "judge-gpt-oss", "judge": "judge-glm"}.
    Yields {role: (backend, model spec)}. Two roles naming the same model share
    one backend. Every model gets the same time limit; closing the context
    stops every GPU.

    ``call_limits`` maps a role to the longest one call to it may take, in
    seconds. The first full run lost 40 minutes to a worker server that held 52
    requests and produced nothing: the server-side limit on a call is 15
    minutes, tried three times. With a limit here, a server that stops
    answering ends the run within three such limits.

    This cannot be done by nesting ``open_backend``: the code repo's ``connect``
    starts the Modal app, and an app that is running cannot be started again.
    So this starts the app once and asks it for one `Model` per spec, exactly
    as ``connect`` does for a single one. The code repo is not changed, and
    every model here is open weights served on the team's GPU with no network.
    """
    root = code_dir(code)
    _load(root)
    if "stub" in names.values():
        raise SystemExit("open_backends serves real models only; use the offline stand-ins "
                         "for a stub run")
    if not minutes:
        raise SystemExit("serving models needs --minutes, the longest the GPUs may stay up")
    models = json.loads((root / "configs" / "models.json").read_text())
    unknown = sorted(set(names.values()) - set(models))
    if unknown:
        raise SystemExit(f"not in the code repo's configs/models.json: {unknown}")
    specs = {name: models[name] for name in dict.fromkeys(names.values())}

    import asyncio

    import modal
    from mas_defense.backends import Served
    from mas_defense.modal_app import Model, app, fetch
    from mas_defense.serving import dollars

    for name, spec in specs.items():
        print(f"{spec['repo']}: at most {minutes:g} minutes up, about ${dollars(minutes):.2f}",
              file=sys.stderr)
    print(f"{len(specs)} GPUs at once: at most ${dollars(minutes) * len(specs):.2f} in all",
          file=sys.stderr)

    limit_of = {}
    for role, name in names.items():
        if call_limits and role in call_limits:
            limit_of[name] = min(call_limits[role], limit_of.get(name, call_limits[role]))

    from contextlib import ExitStack

    with ExitStack() as session:
        # Started from a laptop, this script starts the app and the app lives
        # only as long as the script. Started by scripts/modal_remote.py the
        # script is itself a function of the app, which is already running.
        if modal.is_local():
            session.enter_context(modal.enable_output())
            session.enter_context(app.run())
        # Every download first: a model's time limit starts when its backend is
        # made, and must not run down while another model's weights arrive.
        for spec in specs.values():
            fetch.remote(spec["repo"], spec["revision"])
        opened = {}
        for name, spec in specs.items():
            model = Model(repo=spec["repo"], revision=spec["revision"],
                          args=json.dumps(spec["args"]))

            def call(body, left, model=model, limit=limit_of.get(name)):
                wait = left if limit is None else min(left, limit)
                return asyncio.run(asyncio.wait_for(model.complete.remote.aio(body), wait))

            opened[name] = Served(spec, call, minutes)
        yield {role: (opened[name], specs[name]) for role, name in names.items()}


PING = [{"role": "user", "content": "Reply with the single word: ready"}]


def warm_up(backends: list, limit_minutes: float = 12.0, every: float = 45.0) -> None:
    """Start every model at once, and hold the ones that are up until all are.

    Each model gets one fixed, content-free message, which changes no later
    reply. A model that has answered is asked again every ``every`` seconds
    until the last one answers: the server stops a model that sits idle for two
    minutes, and the first pilot lost its worker and realizer that way while
    the judge was still starting. A model not up after ``limit_minutes`` ends
    the run, so a start-up that hangs does not bill every GPU to the time
    limit."""
    import threading
    import time

    unique = list({id(b): b for b in backends}.values())
    names = [getattr(b, "name", f"model {i}") for i, b in enumerate(unique)]
    ready = [threading.Event() for _ in unique]
    everyone, failed, began = threading.Event(), [], time.monotonic()
    ping = PING

    def keep(i: int) -> None:
        while not everyone.is_set():
            try:
                unique[i].complete(ping, 0)
            except Exception as error:
                failed.append(f"{names[i]}: {type(error).__name__}")
                return
            if not ready[i].is_set():
                ready[i].set()
                print(f"ready: {names[i]} after {time.monotonic() - began:.0f}s",
                      file=sys.stderr, flush=True)
            everyone.wait(every)

    for i in range(len(unique)):
        threading.Thread(target=keep, args=(i,), daemon=True).start()
    try:
        for i, up in enumerate(ready):
            while not up.wait(0.05):
                if failed:
                    raise SystemExit(f"a model failed while starting: {failed[0]}")
                if time.monotonic() - began > limit_minutes * 60:
                    raise SystemExit(f"{names[i]} was not up after {limit_minutes:g} minutes; "
                                     "stopping every GPU")
    finally:
        everyone.set()
