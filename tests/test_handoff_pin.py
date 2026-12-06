"""handoff/COMMITS names the harness commit the teammate's runs are made from.

run.sh makes its run clone at that commit, not at the checkout's HEAD. So the
commit has to be in this history, and nothing a run executes may have changed
since it. If this fails, the run code moved after the pin: write the new
commit into handoff/COMMITS in a commit of its own.
"""
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
COMMITS = ROOT / "handoff" / "COMMITS"
RUN_CODE = ["adaptive_planner", "scripts", "configs", "pyproject.toml", ".gitignore",
            "SAIL_RULE_CHANGE.md", "CONTENT_EDITS_RULE_CHANGE.md"]


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)


def pinned():
    for line in COMMITS.read_text().splitlines():
        if line.startswith("Q3_COMMIT="):
            return line.split("=", 1)[1].strip()
    raise AssertionError("handoff/COMMITS has no Q3_COMMIT line")


@pytest.mark.skipif(not COMMITS.is_file() or shutil.which("git") is None,
                    reason="no handoff/COMMITS here (a run clone at the pinned commit has none)")
def test_the_pinned_commit_is_in_this_history_and_runs_the_same_code():
    if git("rev-parse", "--git-dir").returncode != 0:
        pytest.skip("not a git checkout")
    pin = pinned()
    assert len(pin) == 40
    assert git("merge-base", "--is-ancestor", pin, "HEAD").returncode == 0, \
        "the pinned harness commit is not an ancestor of HEAD"
    changed = git("diff", "--name-only", pin, "--", *RUN_CODE)
    assert changed.returncode == 0 and changed.stdout.strip() == "", \
        f"run code changed since the pin: {changed.stdout.split()}"
    for name in ("CODE_COMMIT", "DATA_COMMIT"):
        assert any(line.startswith(name + "=") and len(line.split("=", 1)[1].strip()) == 40
                   for line in COMMITS.read_text().splitlines()), name
