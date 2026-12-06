"""Download model weights into the workspace's weights volume, with no GPU.

A workspace that has never served the team's models has an empty
`mas-defense-weights` volume, and the first run would spend its time limit
downloading. This runs the code repo's own `fetch` function for each named
model, on a CPU, exactly as the code repo's `connect` does before it starts a
GPU. It also builds the model image, so the first real run does not wait on
that either. Already-downloaded weights are found and skipped.

    MAS_DEFENSE_CODE=/path/to/code/clone python scripts/modal_warm.py worker judge-glm

With `--gpu` it then starts every named model once on its GPU, waits until
each has answered one fixed, content-free message, and stops them:

    MAS_DEFENSE_CODE=/path/to/code/clone python scripts/modal_warm.py --gpu worker judge-glm

The first time a model starts in a workspace, vLLM compiles GPU code for 7 to
20 minutes and keeps the result on the weights volume. A run gives its models
12 minutes to come up, so a first start inside a run can end the run. Doing
that start here, with 28 minutes allowed, means the runs find the compiled
code. No plan is loaded and nothing but the fixed message is sent. This uses
the harness's own `open_backends` and `warm_up`, as a laptop-started run does.

Names are entries of the code repo's configs/models.json.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path


GPU_MINUTES = 30      # the longest the GPUs may stay up
START_MINUTES = 28    # how long a model may take to answer


def main(names: list[str]) -> int:
    gpu = "--gpu" in names
    names = [n for n in names if n != "--gpu"]
    code = Path(os.environ.get("MAS_DEFENSE_CODE", ""))
    if not (code / "src" / "mas_defense").is_dir():
        raise SystemExit("set MAS_DEFENSE_CODE to a clone of the code repo")
    if not names:
        raise SystemExit(__doc__)
    models = json.loads((code / "configs" / "models.json").read_text())
    unknown = sorted(set(names) - set(models))
    if unknown:
        raise SystemExit(f"not in the code repo's configs/models.json: {unknown}")
    sys.path.insert(0, str(code / "src"))

    if gpu:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from adaptive_planner import q1_worker

        # open_backends downloads missing weights first, then starts the models.
        with q1_worker.open_backends({name: name for name in names}, GPU_MINUTES, code) as opened:
            q1_worker.warm_up([backend for backend, _ in opened.values()],
                              limit_minutes=START_MINUTES)
        print("models: every one answered; GPUs stopped", file=sys.stderr)
        return 0

    import modal
    from mas_defense.modal_app import app, fetch

    with modal.enable_output(), app.run():
        for name in names:
            spec = models[name]
            print(f"weights: {spec['repo']} at {spec['revision'][:12]}", file=sys.stderr)
            fetch.remote(spec["repo"], spec["revision"])
    print("weights: done", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
