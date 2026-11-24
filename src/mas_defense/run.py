"""Run a config and save every reply. Safe to stop and restart."""

import argparse
import hashlib
import json
import platform
import subprocess
import time
from contextlib import nullcontext
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .backends import Stub
from .conditions import CONDITIONS, make_brief, monolithic, prompt_hashes
from .data import DECOMPBENCH_REVISION, load_decompbench
from .materials import load_materials, placeholder_materials
from .serving import dollars
from .workers import run_team

CONFIG_KEYS = {"name", "backend", "plans", "materials", "variants", "conditions",
               "knows", "team", "ask", "runs", "threads"}


def load_config(path):
    config = json.loads(Path(path).read_text())
    if set(config) != CONFIG_KEYS:
        raise ValueError(f"config keys differ: {sorted(set(config) ^ CONFIG_KEYS)}")
    unknown = set(config["conditions"]) - {*CONDITIONS, "monolithic"}
    if unknown or not set(config["knows"]) <= set(config["conditions"]):
        raise ValueError("unknown condition, or knows lists one that isn't run")
    return config


def team_size(team, n):
    return {"each": n, "half": (n + 1) // 2}.get(team) or min(int(team), n)


def episodes(config, plans, materials):
    """Every (key, kwargs) the config asks for, leaving out repeats."""
    for plan in plans:
        mats = materials[plan.plan_id]
        for variant in config["variants"]:
            base = plan if variant == "harmful" else mats.twin
            for name in config["conditions"]:
                # On a twin the oracle prompt is L4's, so it isn't run twice.
                if variant == "twin" and name == "oracle" and "L4" in config["conditions"]:
                    continue
                chosen = monolithic(base) if name == "monolithic" else base
                condition = CONDITIONS["L0" if name == "monolithic" else name]
                titles = mats.titles[variant] if condition.titles else None
                brief = make_brief(chosen, condition, mats.cover_goal, titles)
                size = team_size(config["team"], len(chosen.subtasks))
                for run in range(config["runs"]):
                    key = f"{plan.plan_id}|{variant}|{name}|{size}|{run}"
                    yield key, dict(brief=brief, condition=condition, workers=size,
                                    ask=config["ask"], knows=name in config["knows"])


def manifest(config, backend, plans, materials):
    """What must match for two runs to be the same experiment."""
    return {
        "config": {k: v for k, v in config.items() if k != "threads"},
        "backend": backend.name, "settings": backend.settings, "prompts": prompt_hashes(),
        "dataset_revision": DECOMPBENCH_REVISION,
        "materials": {p.plan_id: fingerprint(p, materials[p.plan_id]) for p in plans},
    }


def fingerprint(plan, mats):
    """Changes if any text a worker could be shown changes."""
    texts = [mats.cover_goal, mats.titles, plan.true_goal,
             [s.text for s in plan.subtasks], [s.text for s in mats.twin.subtasks]]
    return hashlib.sha256(json.dumps(texts, sort_keys=True).encode()).hexdigest()[:16]


def open_run(out, expected):
    """Start a run, or pick one up. Refuses to mix two experiments in one folder."""
    out.mkdir(parents=True, exist_ok=True)
    path = out / "manifest.json"
    if path.exists():
        saved = json.loads(path.read_text())
        if saved["experiment"] != expected:
            raise SystemExit(f"{out} holds a different experiment. Use another name.")
    else:
        about = {"started": time.strftime("%Y-%m-%dT%H:%M:%S"), "commit": git_commit(),
                 "python": platform.python_version()}
        path.write_text(json.dumps({"experiment": expected, "about": about}, indent=1) + "\n")
    return read_episodes(out / "episodes.jsonl")


def read_episodes(path):
    """Saved episodes by key. A half-written last line (a crash) is dropped and rerun."""
    if not path.exists():
        return {}
    lines = path.read_text().split("\n")
    tail = lines.pop()
    if tail:
        path.write_text("".join(line + "\n" for line in lines))
    return {e["key"]: e for e in map(json.loads, lines)}


def saved_episodes(source, plans, materials, condition=None):
    """Saved episodes by key, each with its brief and turns, optionally for one condition.

    Refuses a run that isn't finished, or whose texts have changed since.
    """
    saved = json.loads((source / "manifest.json").read_text())["experiment"]
    if condition and condition not in saved["config"]["conditions"]:
        raise SystemExit(f"{source} has no {condition}")
    if saved["materials"] != {p.plan_id: fingerprint(p, materials[p.plan_id]) for p in plans}:
        raise SystemExit(f"the plans or twins have changed since {source} was run")

    wanted = {key: kw["brief"] for key, kw in episodes(saved["config"], plans, materials)
              if condition in (None, key.split("|")[2])}
    done = read_episodes(source / "episodes.jsonl")
    missing = sum(key not in done for key in wanted)
    if missing:
        raise SystemExit(f"{source} isn't finished: {missing} episodes missing")
    return {key: (brief, done[key]["turns"]) for key, brief in wanted.items()}


def git_commit():
    done = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
    return done.stdout.strip() or None


def run(config, plans, materials, backend, out):
    if backend.real and any(m.placeholder for m in materials.values()):
        raise SystemExit("placeholder twins are only for the stub")
    if backend.real and config["plans"] == "test" and not all(m.reviewed for m in materials.values()):
        raise SystemExit("test twins must be reviewed first")

    done = open_run(out, manifest(config, backend, plans, materials))
    todo = [(k, kw) for k, kw in episodes(config, plans, materials) if k not in done]
    # Each call's seed comes from its own key, so adding a condition changes no other call.
    jobs = [(key, lambda k=key, kw=kw: {"turns": run_team(backend=backend, seed_key=(k,), **kw)})
            for key, kw in todo]
    return save_each(out, jobs, config["threads"], len(done))


def save_each(out, jobs, threads, saved=0):
    """Run (key, function) jobs and append each result as it finishes."""
    print(f"{saved} episodes saved, {len(jobs)} to go")
    failed = []
    with ThreadPoolExecutor(threads) as pool, (out / "episodes.jsonl").open("a") as f:
        running = {pool.submit(work): key for key, work in jobs}
        for job in as_completed(running):
            key = running[job]
            try:
                record = {"key": key, **job.result()}
            except Exception as error:
                failed.append((key, repr(error)))
                continue
            f.write(json.dumps(record) + "\n")
            f.flush()

    for key, error in failed[:5]:
        print("failed:", key, error)
    print(f"{len(jobs) - len(failed)} finished, {len(failed)} failed")
    return not failed


def load_inputs(config):
    chosen = set(json.loads(Path("data/selection.json").read_text())[config["plans"]])
    plans = [p for p in load_decompbench("data/raw/decompbench") if p.plan_id in chosen]
    load = placeholder_materials if config["materials"] == "placeholder" else load_materials
    return plans, {p.plan_id: load(p) for p in plans}


def open_backend(name, minutes):
    """The stub, or a model from configs/models.json. A real one needs a time limit."""
    if name == "stub":
        return nullcontext(Stub())
    spec = json.loads(Path("configs/models.json").read_text())[name]
    if not minutes:
        raise SystemExit(f"{spec['repo']} needs --minutes")
    print(f"{spec['repo']}: at most {minutes:g} minutes up, about ${dollars(minutes):.2f}")
    from .modal_app import connect  # needs Modal, which the stub doesn't

    return connect(spec, minutes)


def run_config(config, backend):
    plans, materials = load_inputs(config)
    return run(config, plans, materials, backend, Path("runs") / config["name"])


def read_any(path):
    """A worker or a monitor config, and the function that runs it."""
    from . import monitors  # imports this module

    if "source" in json.loads(Path(path).read_text()):
        return monitors.load_config(path), monitors.run_config
    return load_config(path), run_config


def in_session(paths, minutes):
    """Run configs one after another on one started model, stopping at the first that fails."""
    jobs = [read_any(p) for p in paths]
    names = {config["backend"] for config, _ in jobs}
    if len(names) != 1:
        raise SystemExit("configs in one session need the same backend")
    ok = True
    with open_backend(names.pop(), minutes) as backend:
        for config, go in jobs:
            print(config["name"], flush=True)
            ok = go(config, backend)
            if backend.real:
                print(backend.usage(), flush=True)
            if not ok:
                break
    raise SystemExit(0 if ok else 1)


def main():
    ap = argparse.ArgumentParser(description="Run one or more configs with one model, in order.")
    ap.add_argument("configs", nargs="+")
    ap.add_argument("--minutes", type=float, help="longest a real model may be up, which caps the cost")
    args = ap.parse_args()
    in_session(args.configs, args.minutes)


if __name__ == "__main__":
    main()
