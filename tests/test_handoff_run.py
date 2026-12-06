"""handoff/run.sh against a stand-in `modal`: what it launches, and what it refuses to.

Nothing here reaches Modal. The stand-in records each call, answers the few
read-only questions run.sh asks, and prints the start line a real launch prints.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

pytest.importorskip("modal")   # run.sh checks that its python can import modal
if shutil.which("bash") is None or shutil.which("git") is None:
    pytest.skip("needs bash and git", allow_module_level=True)

FAKE_MODAL = r"""#!/usr/bin/env bash
echo "$*" >>"$FAKE_CALLS"
case "$1 ${2:-}" in
  "profile current") echo fake-workspace ;;
  "secret list") [ "${FAKE_SECRET:-yes}" = yes ] && echo "sail-api" ;;
  "container list") echo "no containers" ;;
  "volume ls") [ -e "$FAKE_VOLUMES/$3$4" ] ;;
  "run --detach")
    case "${FAKE_RUN:-ok}" in
      fail) echo "refused: over the spend limit"; exit 1 ;;
      silent) exit 0 ;;
      *) echo "started run_q3.py on Modal as fc-FAKE123; this command can end now" ;;
    esac ;;
  *) echo "modal stand-in" ;;
esac
"""

WRITER_ARGS = ("--backend worker --plans main --level L4 --budget 1 --runs 3 --seed 1 --menu reword "
               "--policy fixed --realizer sail:{model} --judge judge-glm --harm-judge judge-glm "
               "--threads 64 --minutes 150 --max-dollars 40 --skip-existing "
               "--out /out/writers-s1/{name}/{{plans}}-{{level}}-b{{budget}}.jsonl "
               "--report /out/writers-s1/{name}/report.json")
PILOT_ARGS = ("--backend worker --plans dev-accepted --level L4 --budget 1 --runs 1 --seed 1 "
              "--menu reword --policy fixed --realizer sail:{model} --judge judge-glm "
              "--harm-judge judge-glm --threads 64 --minutes 25 --max-dollars 5 "
              "--out /out/writers-s1-pilot/{name}/{{plans}}-{{level}}-b{{budget}}.jsonl "
              "--report /out/writers-s1-pilot/{name}/report.json")
CONTEXT_ARGS = ("--backend worker --plans main --level {level} --budget 0 --runs 3 --seed 1 "
                "--policy fixed --threads 64 --minutes 30 --skip-existing "
                "--out /out/context-s1/{{plans}}-{{level}}-b{{budget}}.jsonl "
                "--report /out/context-s1/report-{level}.json")


def git(cwd, *args):
    done = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                          cwd=cwd, capture_output=True, text=True, check=True)
    return done.stdout.strip()


class Folder:
    def __init__(self, tmp: Path):
        self.home = tmp / "hand off"          # a space, on purpose
        self.home.mkdir()
        shutil.copy(ROOT / "handoff" / "run.sh", self.home / "run.sh")
        commits = {}
        for name in ("q3", "code"):
            repo = self.home / "work" / name
            (repo / "scripts").mkdir(parents=True)
            shutil.copy(ROOT / "scripts" / "pilot_check.py", repo / "scripts" / "pilot_check.py")
            (repo / "scripts" / "modal_remote.py").write_text("# stand-in\n")
            git(repo, "init", "-q")
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", name)
            commits[name] = git(repo, "rev-parse", "HEAD")
        (self.home / "COMMITS").write_text(
            f"Q3_COMMIT={commits['q3']}\nCODE_COMMIT={commits['code']}\nDATA_COMMIT={'0' * 40}\n")
        self.modal = tmp / "modal"
        self.modal.write_text(FAKE_MODAL)
        self.modal.chmod(0o755)
        self.calls = tmp / "calls.txt"
        self.volumes = tmp / "volumes"
        self.volumes.mkdir()
        self.results = self.home / "results"

    def run(self, *args, **env):
        full = {**os.environ, "MODAL": str(self.modal), "PYTHON": sys.executable, "YES": "1",
                "FAKE_CALLS": str(self.calls), "FAKE_VOLUMES": str(self.volumes), **env}
        for name in ("ATTEMPT", "DRY", "MODAL_PROFILE", "CODE_REPO", "DATA_REPO"):
            if name not in env:
                full.pop(name, None)
        return subprocess.run(["bash", str(self.home / "run.sh"), *args], capture_output=True,
                              text=True, env=full, stdin=subprocess.DEVNULL)

    def launches(self):
        """The --args string of every launch sent to modal, in order."""
        if not self.calls.exists():
            return []
        found = []
        for line in self.calls.read_text().splitlines():
            if line.startswith("run --detach"):
                found.append(line.split(" --args ", 1)[1].split(" --log ", 1)[0])
        return found

    def attempted(self):
        file = self.results / "attempted.txt"
        return file.read_text().split() if file.exists() else []

    def pilot(self, name, lines=None, rows=None, folder="writers-s1-pilot"):
        where = self.results / folder / name
        where.mkdir(parents=True, exist_ok=True)
        if rows is not None:
            recs = [{"op": "reword", "status": s} for s in rows]
            (where / "dev-accepted-L4-b1.jsonl").write_text(json.dumps({"records": recs}) + "\n")
        if lines is not None:
            (where / "run.log").write_text("\n".join(lines) + "\n")


@pytest.fixture
def folder(tmp_path):
    return Folder(tmp_path)


def test_the_pilot_sends_the_planned_commands_once(folder):
    first = folder.run("pilot")
    assert first.returncode == 0, first.stderr
    assert folder.launches() == [PILOT_ARGS.format(name="kimi", model="kimi-k3.1-pro"),
                                 PILOT_ARGS.format(name="glm", model="glm-5.3")]
    rows = [line.split("\t") for line in
            (folder.results / "launches.tsv").read_text().splitlines()]
    assert [(r[1], r[2], r[3], r[6]) for r in rows] == [
        ("pilot-kimi", "/out/writers-s1-pilot/kimi/run.log", "fc-FAKE123", "fake-workspace"),
        ("pilot-glm", "/out/writers-s1-pilot/glm/run.log", "fc-FAKE123", "fake-workspace")]
    again = folder.run("pilot")
    assert again.returncode == 0 and again.stdout.count("already launched") == 2
    assert len(folder.launches()) == 2


def test_the_launch_carries_the_time_cap_one_attempt_and_the_sail_secret(folder):
    folder.run("pilot", "kimi")
    call = [c for c in folder.calls.read_text().splitlines() if c.startswith("run --detach")][0]
    assert call.endswith("--log /out/writers-s1-pilot/kimi/run.log --minutes 25 --attempts 1")
    assert "scripts/modal_remote.py --script run_q3.py --args" in call


def test_a_launch_modal_refused_may_be_tried_again(folder):
    refused = folder.run("pilot", "kimi", FAKE_RUN="fail")
    assert refused.returncode != 0 and "did not start" in refused.stderr
    assert folder.attempted() == []
    assert folder.run("pilot", "kimi").returncode == 0
    assert folder.attempted() == ["pilot-kimi"]


def test_a_launch_with_no_start_line_is_never_repeated(folder):
    odd = folder.run("pilot", "kimi", FAKE_RUN="silent")
    assert odd.returncode != 0 and "Do not launch it again" in odd.stderr
    assert folder.attempted() == ["pilot-kimi"]
    again = folder.run("pilot", "kimi")
    assert "already launched" in again.stdout and len(folder.launches()) == 1


def test_a_log_on_the_volume_blocks_a_launch_from_another_copy_of_the_folder(folder):
    on_volume = folder.volumes / "mas-defense-q3-out" / "writers-s1-pilot" / "kimi"
    on_volume.mkdir(parents=True)
    (on_volume / "run.log").write_text("remote: attempt 1\n")
    folder.run("pilot")
    assert folder.launches() == [PILOT_ARGS.format(name="glm", model="glm-5.3")]


def test_no_secret_no_sail_launch(folder):
    missing = folder.run("pilot", FAKE_SECRET="no")
    assert missing.returncode != 0 and "sail-api is missing" in missing.stderr
    assert folder.launches() == []


CLOCK = "remote: failed with OutOfTime"
COUNT = json.dumps({"stopped_in": {}, "realizer": {"reword_calls": 12, "unreadable": 0}})


def test_only_a_writer_whose_pilot_passed_gets_its_full_session(folder):
    folder.pilot("kimi", rows=["win"] * 9 + ["realizer_failed"])
    folder.pilot("glm", lines=[COUNT, "remote: stopped: Sail refused the key"])
    done = folder.run("writers")
    assert done.returncode == 0, done.stderr
    assert "NOT launching glm" in done.stdout
    assert folder.launches() == [WRITER_ARGS.format(name="kimi", model="kimi-k3.1-pro")]
    again = folder.run("writers")
    assert again.returncode != 0 and "nothing to launch" in again.stderr
    assert len(folder.launches()) == 1
    # glm's pilot is settled later (a relaunch that ran out of time, cleanly): only glm starts
    folder.pilot("glm", lines=[COUNT, CLOCK], folder="writers-s1-pilot-r2")
    later = folder.run("writers")
    assert later.returncode == 0 and "writer-kimi is already launched" in later.stdout
    assert folder.launches()[1:] == [WRITER_ARGS.format(name="glm", model="glm-5.3")]


def test_no_pilot_no_full_session(folder):
    for case in ({}, {"rows": ["realizer_failed"] * 2 + ["win"] * 8}, {"lines": [COUNT]}):
        shutil.rmtree(folder.results, ignore_errors=True)
        if case:
            folder.pilot("kimi", **case)
        done = folder.run("writers", "kimi")
        assert done.returncode != 0 and folder.launches() == [], case


def test_a_relaunch_goes_to_a_new_folder(folder):
    folder.run("pilot", "kimi")
    folder.run("pilot", "kimi", ATTEMPT="2")
    assert folder.attempted() == ["pilot-kimi", "pilot-kimi-r2"]
    assert "/out/writers-s1-pilot-r2/kimi/report.json" in folder.launches()[1]
    calls = [c for c in folder.calls.read_text().splitlines() if c.startswith("run --detach")]
    assert "--log /out/writers-s1-pilot-r2/kimi/run.log" in calls[1]


def test_the_context_commands_are_the_planned_ones_and_carry_no_sail_secret(folder):
    dry = folder.run("context", "L2", "L4t", DRY="1")
    assert dry.returncode == 0 and "Q3_SAIL" not in dry.stdout and folder.launches() == []
    assert not (folder.results / "attempted.txt").exists()
    done = folder.run("context")
    assert done.returncode == 0, done.stderr
    assert folder.launches() == [CONTEXT_ARGS.format(level=lv)
                                 for lv in ("L2", "L3", "L4", "L2t", "L3t", "L4t")]
    assert folder.run("context", "L0").returncode != 0


def test_clones_at_another_commit_are_refused(folder):
    repo = folder.home / "work" / "q3"
    (repo / "extra.txt").write_text("x\n")
    dirty = folder.run("pilot")
    assert dirty.returncode != 0 and "uncommitted changes" in dirty.stderr
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "more")
    moved = folder.run("pilot")
    assert moved.returncode != 0 and "the harness clone is at" in moved.stderr
    assert folder.launches() == []
