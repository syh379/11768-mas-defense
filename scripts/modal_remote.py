"""Run a Q3 script on Modal itself, so the laptop that started it can be off.

Started the usual way, `scripts/run_q3.py` runs on the laptop and holds the
Modal app open; when the laptop sleeps, Modal stops the app and the cell in
progress is lost. Here the same script runs inside a small CPU function of the
same app, started detached:

  modal run --detach scripts/modal_remote.py --script run_q3.py \
      --args "--backend worker ... --minutes 60 --out /out/content-harm/{plans}-{level}-b{budget}.jsonl" \
      --log /out/content-harm/run-L4.log --minutes 60

The command returns as soon as the function has started. The app then lives
until the function returns, and the function's own time limit is the backstop.

What is different from a laptop run, and what is not:

  * The models are the code repo's `Model` class, unchanged, with no network.
    The worker check (`check_frozen`) runs as always.
  * The harness and the code repo go up as fresh `git clone`s of a commit, made
    by the launcher, so the provenance check sees a clean tree at that commit.
    $Q3_CLONE and $CODE_CLONE name the two clones.
  * The plans have to be where the function can read them. They are put in a
    private Modal volume (`mas-defense-q3-data`) before the run and the volume
    is deleted after it. Until now plan text only passed through Modal's
    memory; for the length of the run it is also stored there. This is the one
    data-handling change, and it is the price of not needing the laptop.
  * Rows and logs are written to a second volume (`mas-defense-q3-out`),
    fetched with `modal volume get`, then deleted there too.

Nothing here prints or logs plan, goal, step or reply text.
"""
from __future__ import annotations

import os
import shlex
import sys
import time
from pathlib import Path

import modal

LOCAL = modal.is_local()
CODE = Path(os.environ.get("CODE_CLONE", "")) if LOCAL else Path("/code")
if LOCAL and not (CODE / "src" / "mas_defense").is_dir():
    raise SystemExit("set CODE_CLONE and Q3_CLONE to fresh clones of the code repo and "
                     "of this repo (see the module docstring)")
sys.path.insert(0, str(CODE / "src"))

from mas_defense.modal_app import app  # noqa: E402  the code repo's app: the models are its classes

image = modal.Image.debian_slim(python_version="3.12").apt_install("git").pip_install(
    "numpy", "pyyaml", f"modal=={modal.__version__}")
if LOCAL:
    image = (image.add_local_dir(str(CODE), "/code", copy=True)
             .add_local_dir(os.environ["Q3_CLONE"], "/q3", copy=True))

plans = modal.Volume.from_name("mas-defense-q3-data")
out = modal.Volume.from_name("mas-defense-q3-out", create_if_missing=True)

HOURS = 3600


class Tee:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, text):
        for s in self.streams:
            s.write(text)
            s.flush()

    def flush(self):
        for s in self.streams:
            s.flush()


# A realizer on Sail needs its key. It is the Modal secret `sail-api` (one variable,
# SAIL_API_KEY), made by whoever owns the key; set Q3_SAIL=1 when launching to attach it.
# The container imports this file too and must list the same objects as the launch did,
# or Modal refuses to start the function. Q3_SAIL exists only on the launching machine,
# so inside the container the test is whether the secret put its variable there.
WITH_SAIL = bool(os.environ.get("Q3_SAIL") if LOCAL else os.environ.get("SAIL_API_KEY"))
secrets = [modal.Secret.from_name("sail-api")] if WITH_SAIL else []


@app.function(image=image, volumes={"/data": plans, "/out": out}, cpu=4, memory=8192,
              timeout=3 * HOURS, max_containers=1, secrets=secrets)
def drive(script: str, argv: list[str], log: str, minutes: float, attempts: int = 2) -> int:
    """Run /q3/scripts/<script> with argv, in this process: the models can only
    be reached from a process Modal started. ``minutes`` is the whole
    allowance; `--minutes` in argv is rewritten to what is left of it, so a
    second attempt (with --skip-existing) cannot run past it."""
    import runpy
    import traceback

    os.environ.update(MAS_DEFENSE_CODE="/code", MAS_DEFENSE_DATA="/data/data")
    os.chdir("/q3")
    began, code = time.monotonic(), 1
    Path(log).parent.mkdir(parents=True, exist_ok=True)
    with open(log, "a") as f:
        err, sys.stderr = sys.stderr, Tee(sys.stderr, f)
        try:
            for attempt in range(1, attempts + 1):
                left = minutes - (time.monotonic() - began) / 60
                if left < 10:
                    print(f"remote: time used up before attempt {attempt}", file=sys.stderr)
                    break
                args = list(argv)
                if "--minutes" in args:
                    args[args.index("--minutes") + 1] = f"{left:.0f}"
                sys.argv = [script, *args]
                print(f"remote: attempt {attempt}, {left:.0f} minutes left", file=sys.stderr)
                try:
                    runpy.run_path(f"/q3/scripts/{script}", run_name="__main__")
                    code = 0
                except SystemExit as stop:
                    code = stop.code if isinstance(stop.code, int) else int(bool(stop.code))
                    if stop.code and not isinstance(stop.code, int):
                        print(f"remote: stopped: {stop.code}", file=sys.stderr)
                except Exception as error:      # where and what kind; a message may quote a prompt
                    code = 1
                    where = "".join(traceback.format_tb(error.__traceback__)[-6:])
                    print(f"remote: failed with {type(error).__name__}\n{where}", file=sys.stderr)
                print(f"remote: attempt {attempt} exit {code}", file=sys.stderr)
                out.commit()
                if code == 0:
                    break
        finally:
            sys.stderr = err
    out.commit()
    return code


@app.local_entrypoint()
def main(script: str, args: str, log: str, minutes: float = 60, attempts: int = 2):
    call = drive.spawn(script, shlex.split(args), log, minutes, attempts)
    print(f"started {script} on Modal as {call.object_id}; this command can end now")
