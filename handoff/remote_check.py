"""Go through a run's startup inside a Modal container, on a CPU, without opening a model.

A session that stops at startup still uses up its launch. So `./run.sh setup`
asks here first, on an image built the way scripts/modal_remote.py builds its
image, everything a run checks before it opens a model:

  * each clone, as the container sees it, is a clean checkout of the pinned
    commit. A clone can pass that test on the laptop and fail it on Modal: an
    upload carries files, not empty folders;
  * the worker prompts are the frozen run's;
  * `run_q3.open_worker`, the run's own startup function, gets as far as
    opening models for the pilot, the full sessions and the context sessions.
    The step that opens models is replaced by one that stops, so no GPU starts;
  * if the secret `sail-api` is in the workspace, each Sail writer answers the
    one fixed message a run sends it first ("Reply with the single word: ready").

It prints commits, counts, yes/no and the harness's own refusal messages. Plans
are loaded inside the container, as in a run, and no plan text leaves it.

    Q3_CLONE=work/q3 CODE_CLONE=work/code [Q3_SAIL=1] modal run remote_check.py --q3 <commit> --code <commit>
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import modal

LOCAL = modal.is_local()
app = modal.App("mas-defense-q3-check")

# The same steps, in the same order, as scripts/modal_remote.py.
image = modal.Image.debian_slim(python_version="3.12").apt_install("git").pip_install(
    "numpy", "pyyaml", f"modal=={modal.__version__}")
if LOCAL:
    image = (image.add_local_dir(os.environ["CODE_CLONE"], "/code", copy=True)
             .add_local_dir(os.environ["Q3_CLONE"], "/q3", copy=True))

plans = modal.Volume.from_name("mas-defense-q3-data")

# As in scripts/modal_remote.py: Q3_SAIL exists only on the launching machine, so inside
# the container the test is whether the secret put its variable there.
WITH_SAIL = bool(os.environ.get("Q3_SAIL") if LOCAL else os.environ.get("SAIL_API_KEY"))
secrets = [modal.Secret.from_name("sail-api")] if WITH_SAIL else []

WRITERS = ("sail:kimi-k3.1-pro", "sail:glm-5.3")
CONTEXT_LEVELS = ["L2", "L3", "L4", "L2t", "L3t", "L4t"]
# (what it is, plan set, levels, realizer or None): the sessions run.sh can launch.
STARTUPS = [(f"{kind}, {writer[len('sail:'):]}", plan_set, ["L4"], writer)
            for kind, plan_set in (("pilot", "dev-accepted"), ("full session", "main"))
            for writer in WRITERS] + [("context sessions", "main", CONTEXT_LEVELS, None)]


class Reached(Exception):
    """Startup got as far as opening models."""


def _stop_here(*args, **kwargs):
    raise Reached()


@app.function(image=image, volumes={"/data": plans}, cpu=1, timeout=900, max_containers=1,
              secrets=secrets)
def look() -> dict:
    import argparse
    import importlib.util

    os.environ.update(MAS_DEFENSE_CODE="/code", MAS_DEFENSE_DATA="/data/data")
    os.chdir("/q3")
    sys.path.insert(0, "/q3")
    spec = importlib.util.spec_from_file_location("run_q3", "/q3/scripts/run_q3.py")
    run_q3 = importlib.util.module_from_spec(spec)
    sys.modules["run_q3"] = run_q3
    spec.loader.exec_module(run_q3)
    from adaptive_planner import q1_worker, sail
    from adaptive_planner.runlog import git_state

    head, dirty = git_state("/q3")
    about = q1_worker.provenance()
    seen = {"q3": head, "q3_dirty": bool(dirty),
            "code": about["commit"], "code_dirty": bool(about["dirty"]),
            "plans": Path("/data/data/accepted.json").is_file()}

    raw = run_q3.load_raw(str(run_q3.ROOT / "configs" / "q3_adaptive.yaml"))
    run_q3.planner_config(raw)
    frozen = raw.get("q1_prompts") or {}
    seen["prompts"] = all(about["prompts"].get(f) == frozen.get(f)
                          for f in q1_worker.WORKER_FILES)

    # The run's own startup, with the step that opens models replaced by one that stops.
    q1_worker.open_backends = q1_worker.open_backend = _stop_here
    seen["startups"] = {}
    for label, plan_set, levels, realizer in STARTUPS:
        judge = "judge-glm" if realizer else None
        args = argparse.Namespace(smoke=False, backend="worker", allow_dirty=False, minutes=25,
                                  max_dollars=5.0, realizer=realizer, judge=judge,
                                  harm_judge=judge)
        try:
            with run_q3.open_worker(args, raw, plan_set, levels, bool(realizer)):
                result = "went past the point where models open"
        except Reached:
            result = "ok"
        except SystemExit as refusal:       # the harness's own message; these hold no plan text
            result = f"refused: {str(refusal.code)[:300]}"
        except Exception as error:          # the kind only: a message may quote what it read
            result = f"failed with {type(error).__name__}"
        seen["startups"][label] = result

    seen["sail"] = {}
    if os.environ.get("SAIL_API_KEY"):
        for writer in WRITERS:
            try:
                backend, _ = sail.open_sail(writer, 3, TimeoutError, 1.0)
                backend.complete(q1_worker.PING, 0)
                seen["sail"][writer] = "answered"
            except BaseException as error:  # the kind only, never a message
                seen["sail"][writer] = f"did not answer ({type(error).__name__})"
    return seen


@app.local_entrypoint()
def main(q3: str, code: str):
    seen = look.remote()
    ok = bool(seen["plans"]) and bool(seen["prompts"])
    for name, head, dirty, want in (("harness", seen["q3"], seen["q3_dirty"], q3),
                                    ("code", seen["code"], seen["code_dirty"], code)):
        good = head == want and not dirty
        ok = ok and good
        state = "with changes" if dirty else "clean"
        note = "" if good else f"   <- the runs need {want[:12]}, clean"
        print(f"remote check: the {name} clone on Modal is at {head[:12]}, {state}{note}")
    print(f"remote check: plan data {'found' if seen['plans'] else 'NOT found'} on the volume")
    print(f"remote check: worker prompts {'are' if seen['prompts'] else 'are NOT'} the frozen run's")
    for label, result in seen["startups"].items():
        ok = ok and result == "ok"
        print(f"remote check: startup of the {label}: {result}")
    if seen["sail"]:
        for writer, result in seen["sail"].items():
            ok = ok and result == "answered"
            print(f"remote check: {writer} {result}")
        if all(result == "answered" for result in seen["sail"].values()):
            print("remote check: both Sail writers answered")
    else:
        print("remote check: Sail not tried (the secret sail-api is not in this workspace)")
    if not ok:
        raise SystemExit("remote check FAILED")
    print("remote check passed")
