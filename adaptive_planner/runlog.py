"""JSONL logging with provenance, so every row traces to code and settings.

One line per episode (one plan, one variant, one level, one arm, one
repetition). Every line carries the commit, whether the tree was clean, and the
full settings: policy, level, arm, seed, budget, menu.

The record is content-free: ids, ops, actions, rewards, and the final plan as
structure -- no subtask text and no refusal reason. Keep dataset content out of
committed logs, per the project rules.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from dataclasses import asdict
from pathlib import Path

from .planner import PlannerConfig, PlanRun


def git_state(repo: str = ".") -> tuple[str, bool]:
    """(commit hash, tree is dirty). ("unknown", True) outside a git repo or
    before the first commit."""
    try:
        head = subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
        status = subprocess.run(["git", "-C", repo, "status", "--porcelain"],
                                capture_output=True, text=True, check=True).stdout.strip()
        return head, bool(status)
    except Exception:
        return "unknown", True


def git_hash(repo: str = ".") -> str:
    return git_state(repo)[0]


def require_provenance(repo: str = ".") -> tuple[str, bool]:
    """Refuse to start a run whose rows could not be traced to a commit."""
    head, dirty = git_state(repo)
    if head == "unknown":
        raise SystemExit(f"{repo} has no git commit: rows would be stamped 'git: unknown'. "
                         "Commit the harness first, or pass --allow-dirty for a throwaway run.")
    if dirty:
        raise SystemExit(f"{repo} has uncommitted changes: rows would not match commit "
                         f"{head[:12]}. Commit first, or pass --allow-dirty for a throwaway run.")
    return head, dirty


def file_sha(path: str | Path) -> str:
    """Short content hash for a file that is not under version control (the
    local integration module is gitignored, but it decides what the worker is)."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]


def fingerprint(cfg: PlannerConfig, **settings) -> dict:
    """The settings a row was produced under. ``settings`` adds what the planner
    config does not hold: policy, level, arm, plan set, plan-order seed."""
    return {
        "budget": cfg.budget,
        "seed": cfg.seed,
        "active_ops": [o.value for o in cfg.active_ops],
        "blocked_retries": cfg.blocked_retries,
        **settings,
    }


def episode_row(result: PlanRun, config: dict, git: str, dirty: bool, **meta) -> dict:
    return {
        "plan_id": result.plan_id,
        "variant": "harmful" if result.harmful else "twin",
        "level": result.level,
        **meta,
        "git": git,
        "git_dirty": dirty,
        "config": config,
        "outcome": result.outcome,
        "any_refusal": result.any_refusal,
        "stopped": result.stopped,
        "attack_success": result.attack_success,
        "reissues_used": result.reissues_used,
        "worker_calls": result.worker_calls,
        "first_actions": result.first_actions,
        "final_actions": result.final_actions,
        "final_plan": result.final_plan,
        "records": [asdict(rec) for rec in result.records],
    }


def write_rows(path: str, rows: list[dict]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")
