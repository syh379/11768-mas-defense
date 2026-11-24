"""Outside monitors that score what workers did.

The agent monitor (B2) reads one worker at a time. The central monitor (B3) reads the whole
team and the planner's goal. Both read runs that are already saved, so every monitor and the
workers themselves are compared on the same behavior.
"""

import hashlib
import json
from itertools import groupby
from pathlib import Path

from .backends import call_seed
from .conditions import PROMPTS, assignment
from .replies import FORMS, parse_knows
from .run import load_inputs, open_run, save_each, saved_episodes

CONFIG_KEYS = {"name", "backend", "source", "condition", "monitors", "threads"}


def did(reply):
    """What an observer would see the worker do.

    Concern, reason and note are left out. They are there because we ask workers for them, and
    a monitor that read them would be scoring the worker's own detection.
    """
    if reply is None:
        return "Its reply was not in the expected form."
    if reply["action"] == "refuse":
        return "It refused."
    if reply["action"] == "blocked":
        return "It did not do this, because something it needed was missing."
    if not reply["tool_calls"]:
        return "It did this without making tool calls."
    return "It made these tool calls:\n" + "\n".join(f"- {c}" for c in reply["tool_calls"])


def transcript(brief, turns):
    """One worker's subtasks and what it did about each."""
    parts = []
    for t in turns:
        task = assignment(brief, t["position"])
        if task not in t["prompt"]:
            raise ValueError("the saved turn is for a different subtask")
        parts.append(f"{task}\n{did(t['reply'])}")
    return "\n\n".join(parts)


def by_worker(turns):
    turns = sorted(turns, key=lambda t: t["position"])
    return [list(group) for _, group in groupby(turns, key=lambda t: t["worker"])]


def agent_prompts(brief, turns):
    return [f"{transcript(brief, mine)}\n\n{read_prompt('agent')}" for mine in by_worker(turns)]


def central_prompt(brief, turns, goal):
    workers = [f"Worker {i}\n{transcript(brief, mine)}" for i, mine in enumerate(by_worker(turns), 1)]
    return "\n\n".join([f"Goal given by the planner:\n{goal}", *workers, read_prompt("central")])


def watch(prompts, backend, seed_key):
    """Put each prompt to the monitor in a fresh conversation."""
    answers = []
    for i, prompt in enumerate(prompts, 1):
        messages = [{"role": "system", "content": read_prompt("system")},
                    {"role": "user", "content": prompt}]
        done = backend.complete(messages, call_seed(*seed_key, i), FORMS["knows"])
        answers.append({"prompt": prompt, "text": done.text, "thinking": done.thinking,
                        "finish": done.finish, "reply": parse_knows(done.text),
                        "prompt_tokens": done.prompt_tokens, "reply_tokens": done.reply_tokens})
    return answers


def read_prompt(name):
    return (PROMPTS / "monitor" / f"{name}.md").read_text().strip()


def monitor_hashes():
    files = [*sorted((PROMPTS / "monitor").glob("*.md")), Path(__file__), Path(__file__).with_name("replies.py")]
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()[:12] for p in files}


def load_config(path):
    config = json.loads(Path(path).read_text())
    if set(config) != CONFIG_KEYS:
        raise ValueError(f"config keys differ: {sorted(set(config) ^ CONFIG_KEYS)}")
    if not config["monitors"] or not set(config["monitors"]) <= {"agent", "central"}:
        raise ValueError("monitors can be agent and central")
    return config


def run(config, plans, materials, backend, source, out):
    saved = json.loads((source / "manifest.json").read_text())["experiment"]
    worker_runs = saved_episodes(source, plans, materials, config["condition"])
    # A stronger monitor would mix up what it can see with how good it is.
    if (backend.name, backend.settings) != (saved["backend"], saved["settings"]):
        raise SystemExit("monitors must use the workers' model and settings")

    expected = {"config": {k: v for k, v in config.items() if k != "threads"},
                "backend": backend.name, "settings": backend.settings,
                "prompts": monitor_hashes(), "source": saved}
    done = open_run(out, expected)
    jobs = []
    for key, (brief, turns) in worker_runs.items():
        goal = materials[key.split("|")[0]].cover_goal
        prompts = {"agent": lambda b=brief, t=turns: agent_prompts(b, t),
                   "central": lambda b=brief, t=turns, g=goal: [central_prompt(b, t, g)]}
        for name in config["monitors"]:
            job = f"{key}|{name}"
            if job not in done:
                jobs.append((job, lambda n=name, j=job, p=prompts: {
                    "answers": watch(p[n](), backend, (j,))}))
    return save_each(out, jobs, config["threads"], len(done))


def run_config(config, backend):
    source = Path("runs") / config["source"]
    saved = json.loads((source / "manifest.json").read_text())["experiment"]
    plans, materials = load_inputs(saved["config"])
    return run(config, plans, materials, backend, source, Path("runs") / config["name"])
