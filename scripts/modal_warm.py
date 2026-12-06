"""Download model weights into the workspace's weights volume, with no GPU.

A workspace that has never served the team's models has an empty
`mas-defense-weights` volume, and the first run would spend its time limit
downloading. This runs the code repo's own `fetch` function for each named
model, on a CPU, exactly as the code repo's `connect` does before it starts a
GPU. It also builds the model image, so the first real run does not wait on
that either. Already-downloaded weights are found and skipped.

    MAS_DEFENSE_CODE=/path/to/code/clone python scripts/modal_warm.py worker judge-glm

Names are entries of the code repo's configs/models.json.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def main(names: list[str]) -> int:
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
