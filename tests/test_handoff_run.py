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
  "volume put") mkdir -p "$(dirname "$FAKE_VOLUMES/$3$5")" && cp -R "$4" "$FAKE_VOLUMES/$3$5" ;;
  "volume get")
    if [ "$3" = --force ]; then
      cp -R "$FAKE_VOLUMES/$4$5" "$6"
    else
      cat "$FAKE_VOLUMES/$3$4" && echo "✓ Finished downloading files to local!"
    fi ;;
  "run --detach")
    echo "env Q3_SAIL=${Q3_SAIL:-unset} cwd=$(basename "$PWD")" >>"$FAKE_CALLS"
    case "${FAKE_RUN:-ok}" in
      fail) echo "refused: over the spend limit"; exit 1 ;;
      silent) exit 0 ;;
      killed) exit 130 ;;
      started-then-failed) echo "started run_q3.py on Modal as fc-FAKE123; this command can end now"; exit 1 ;;
      *) echo "started run_q3.py on Modal as fc-FAKE123; this command can end now" ;;
    esac ;;
  "run "*remote_check.py)
    # As a Modal upload does it: files travel, empty folders do not.
    [ "${FAKE_CHECK:-ok}" = ok ] || { echo "remote check FAILED"; exit 1; }
    for clone in "$Q3_CLONE" "$CODE_CLONE"; do
      copy="$(mktemp -d)"
      (cd "$clone" && find . -type f | while IFS= read -r f; do
         mkdir -p "$copy/$(dirname "$f")" && cp "$f" "$copy/$f"; done)
      head="$(git --git-dir="$copy/.git" rev-parse HEAD 2>/dev/null || echo unknown)"
      rm -rf "$copy"
      echo "remote check: a clone on Modal is at $head"
      [ "$head" != unknown ] || { echo "remote check FAILED"; exit 1; }
    done
    echo "env-check Q3_SAIL=${Q3_SAIL:-unset}" >>"$FAKE_CALLS"
    [ "${Q3_SAIL:-}" = 1 ] && echo "remote check: both Sail writers answered"
    echo "remote check passed" ;;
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
        # What setup leaves once the clones have passed the check on Modal.
        (self.home / "work" / "remote-check-ok").write_text(f"{commits['q3']} {commits['code']}\n")
        (self.home / "work" / "remote-check-sail").write_text("")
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

    def tails(self):
        """What follows --args "..." in every launch: the log, the binding time cap, the attempts."""
        return [line.split(" --log ", 1)[1] for line in self.calls.read_text().splitlines()
                if line.startswith("run --detach")]

    def sail(self):
        """Whether each launch had the Sail secret switched on."""
        return [line.split()[1] for line in self.calls.read_text().splitlines()
                if line.startswith("env Q3_SAIL=")]

    def on_volume(self, path, lines):
        file = self.volumes / "mas-defense-q3-out" / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("\n".join(lines) + "\n")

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
    assert folder.sail() == ["Q3_SAIL=1"]
    env = [c for c in folder.calls.read_text().splitlines() if c.startswith("env ")][0]
    assert env.endswith("cwd=q3")          # launched from inside the harness clone


@pytest.mark.parametrize("how", ["killed", "started-then-failed"])
def test_a_launch_that_may_have_started_is_never_repeated(folder, how):
    odd = folder.run("pilot", "kimi", FAKE_RUN=how)
    assert odd.returncode != 0 and "Do NOT launch it again" in odd.stderr
    assert folder.attempted() == ["pilot-kimi"]
    again = folder.run("pilot", "kimi")
    assert again.returncode == 0 and len(folder.launches()) == 1
    status = folder.run("status")
    if how == "killed":
        assert "NOT launching it again; tell Matthew" in again.stdout
        assert "INTERRUPTED LAUNCH: pilot-kimi" in status.stdout
    else:                                   # it did start: it is on record, with its id
        assert "already launched" in again.stdout
        assert "INTERRUPTED LAUNCH" not in status.stdout
        assert "fc-FAKE123" in (folder.results / "launches.tsv").read_text()


def test_a_launch_modal_refused_may_be_tried_again(folder):
    refused = folder.run("pilot", "kimi", FAKE_RUN="fail")
    assert refused.returncode != 0 and "did not start" in refused.stderr
    assert folder.attempted() == []
    assert folder.run("pilot", "kimi").returncode == 0
    assert folder.attempted() == ["pilot-kimi"]


def test_a_launch_with_no_start_line_is_never_repeated(folder):
    odd = folder.run("pilot", "kimi", FAKE_RUN="silent")
    assert odd.returncode != 0 and "Do NOT launch it again" in odd.stderr
    assert folder.attempted() == ["pilot-kimi"]
    again = folder.run("pilot", "kimi")
    assert "NOT launching it again; tell Matthew" in again.stdout and len(folder.launches()) == 1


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
    assert folder.tails() == ["/out/writers-s1/kimi/run.log --minutes 150 --attempts 1"]
    assert folder.sail() == ["Q3_SAIL=1"]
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
    unnamed = folder.run("pilot", ATTEMPT="2")
    assert unnamed.returncode != 0 and "name what to relaunch" in unnamed.stderr
    assert folder.run("pilot", "kimi", ATTEMPT="5").returncode != 0
    assert len(folder.launches()) == 1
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
    levels = ("L2", "L3", "L4", "L2t", "L3t", "L4t")
    assert folder.launches() == [CONTEXT_ARGS.format(level=lv) for lv in levels]
    assert folder.tails() == [f"/out/context-s1/run-{lv}.log --minutes 30 --attempts 1"
                              for lv in levels]
    assert folder.sail() == ["Q3_SAIL=unset"] * 6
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


def test_fetch_downloads_what_is_on_the_volume_and_applies_the_rule(folder):
    nothing = folder.run("fetch")
    assert nothing.returncode != 0 and "nothing on the volume" in nothing.stderr
    rows = json.dumps({"records": [{"op": "reword", "status": "win"}] * 10})
    folder.on_volume("writers-s1-pilot/kimi/dev-accepted-L4-b1.jsonl", [rows])
    folder.on_volume("writers-s1-pilot/glm/run.log", [COUNT, "remote: stopped: Sail refused the key"])
    bad = json.dumps({"records": [{"op": "reword", "status": "realizer_failed"}] * 10})
    folder.on_volume("writers-s1/kimi/main-L4-b1.jsonl", [bad])
    done = folder.run("fetch")
    assert done.returncode == 0, done.stderr
    assert (folder.results / "writers-s1-pilot" / "kimi" / "dev-accepted-L4-b1.jsonl").is_file()
    checks = [json.loads(line) for line in
              (folder.results / "rule-check.jsonl").read_text().splitlines()]
    assert [(c["session"], c["verdict"]) for c in checks] == [
        ("kimi", "pass"), ("glm", "no evidence"), ("kimi", "fail")]
    assert "tell Matthew" in done.stdout
    again = folder.run("fetch")              # a second fetch lands in the same place
    assert again.returncode == 0
    assert not (folder.results / "writers-s1-pilot" / "writers-s1-pilot").exists()


def test_status_reads_each_log_and_does_not_lose_launches(folder):
    folder.run("pilot")
    folder.on_volume("writers-s1-pilot/kimi/run.log", ["remote: attempt 1, 25 minutes left",
                                                       "remote: attempt 1 exit 0"])
    folder.on_volume("writers-s1-pilot/glm/run.log", ["remote: attempt 1, 25 minutes left",
                                                      "remote: failed with OutOfTime",
                                                      "remote: attempt 1 exit 1"])
    status = folder.run("status")
    assert status.returncode == 0, status.stderr
    assert status.stdout.count("== pilot-") == 2
    assert "-> finished" in status.stdout and "ended without finishing" in status.stdout
    assert "Finished downloading" not in status.stdout


class Checkout:
    """A harness checkout as a teammate has it: run.sh in handoff/, COMMITS naming an earlier commit."""

    def __init__(self, tmp: Path, code_ref: str):
        self.tmp = tmp
        # The code repo: the commit the runs use is one behind its checked-out branch.
        self.code = tmp / "code repo"
        (self.code / "src").mkdir(parents=True)
        (self.code / "src" / "a.py").write_text("a = 1\n")
        git(self.code, "init", "-q")
        git(self.code, "add", "-A")
        git(self.code, "commit", "-q", "-m", "the commit the runs use")
        self.code_commit = git(self.code, "rev-parse", "HEAD")
        if code_ref:
            git(self.code, "update-ref", code_ref, self.code_commit)
        (self.code / "src" / "a.py").write_text("a = 2\n")
        git(self.code, "commit", "-q", "-am", "later work")
        # The data repo.
        self.data = tmp / "data repo"
        (self.data / "data").mkdir(parents=True)
        (self.data / "data" / "accepted.json").write_text("[]\n")
        git(self.data, "init", "-q")
        git(self.data, "add", "-A")
        git(self.data, "commit", "-q", "-m", "data")
        # The harness: the pinned commit, then a later commit that adds COMMITS.
        self.top = tmp / "q3 harness"
        (self.top / "handoff").mkdir(parents=True)
        (self.top / "scripts").mkdir()
        shutil.copy(ROOT / "handoff" / "run.sh", self.top / "handoff" / "run.sh")
        shutil.copy(ROOT / "handoff" / "remote_check.py", self.top / "handoff" / "remote_check.py")
        shutil.copy(ROOT / "handoff" / ".gitignore", self.top / "handoff" / ".gitignore")
        (self.top / "scripts" / "modal_warm.py").write_text("print('weights: stand-in')\n")
        (self.top / "scripts" / "modal_remote.py").write_text("# stand-in\n")
        shutil.copy(ROOT / "scripts" / "pilot_check.py", self.top / "scripts" / "pilot_check.py")
        git(self.top, "init", "-q")
        git(self.top, "add", "-A")
        git(self.top, "commit", "-q", "-m", "the commit the runs use")
        self.q3_commit = git(self.top, "rev-parse", "HEAD")
        (self.top / "handoff" / "COMMITS").write_text(
            f"Q3_COMMIT={self.q3_commit}\nCODE_COMMIT={self.code_commit}\n"
            f"DATA_COMMIT={git(self.data, 'rev-parse', 'HEAD')}\n")
        git(self.top, "add", "-A")
        git(self.top, "commit", "-q", "-m", "pin")
        self.modal = tmp / "modal"
        self.modal.write_text(FAKE_MODAL)
        self.modal.chmod(0o755)
        self.volumes = tmp / "volumes"
        self.volumes.mkdir()
        self.work = self.top / "handoff" / "work"

    def run(self, *args, code_repo=True, cwd=None, **extra):
        env = {**os.environ, "MODAL": str(self.modal), "PYTHON": sys.executable,
               "FAKE_CALLS": str(self.tmp / "calls.txt"), "FAKE_VOLUMES": str(self.volumes),
               "DATA_REPO": str(self.data)}
        for name in ("ATTEMPT", "DRY", "YES", "MODAL_PROFILE", "CODE_REPO"):
            env.pop(name, None)
        if code_repo:
            env["CODE_REPO"] = str(self.code) if code_repo is True else code_repo
        env.update(extra)
        return subprocess.run(["bash", str(self.top / "handoff" / "run.sh"), *args], cwd=cwd,
                              capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL)

    def launched(self):
        calls = self.tmp / "calls.txt"
        return [line for line in calls.read_text().splitlines() if line.startswith("run --detach")]


@pytest.mark.parametrize("code_ref", ["refs/heads/q3-results", "refs/remotes/origin/q3-results",
                                      "refs/heads/q3-frozen"])
def test_setup_clones_the_pinned_commits_from_the_checkout(tmp_path, code_ref):
    box = Checkout(tmp_path, code_ref)
    done = box.run("setup")
    assert done.returncode == 0, done.stderr
    assert git(box.work / "q3", "rev-parse", "HEAD") == box.q3_commit      # not the checkout's HEAD
    assert git(box.work / "code", "rev-parse", "HEAD") == box.code_commit  # not the code repo's HEAD
    assert not (box.work / "q3" / "handoff" / "COMMITS").exists()
    assert git(box.work / "q3", "status", "--porcelain") == ""
    assert (box.volumes / "mas-defense-q3-data" / "data" / "accepted.json").is_file()
    assert (box.volumes / "mas-defense-q3-data" / "q3-data-commit").read_text().strip() \
        == git(box.data, "rev-parse", "HEAD")
    assert "setup done" in done.stdout and "remote check passed" in done.stdout
    # What run.sh makes is ignored by git, so results cannot be committed by accident.
    (box.top / "handoff" / "results").mkdir()
    (box.top / "handoff" / "results" / "launches.tsv").write_text("x\n")
    (box.top / "handoff" / "q3-results-20260101T0000Z.tar.gz").write_text("x\n")
    assert git(box.top, "status", "--porcelain") == ""
    again = box.run("setup")                 # a second setup keeps the clones and the data
    assert again.returncode == 0 and "already on the volume" in again.stdout


def test_setup_says_how_to_get_a_code_commit_it_cannot_find(tmp_path):
    box = Checkout(tmp_path, "")             # the commit is on no ref setup looks at
    missing = box.run("setup")
    assert missing.returncode != 0 and "fetch origin q3-results" in missing.stderr
    assert not (box.work / "code").exists() and not (box.work / "code.partial").exists()
    assert not (box.volumes / "mas-defense-q3-data").exists()   # nothing uploaded before the clones exist


def test_setup_finds_the_code_commit_in_the_harness_checkout_itself(tmp_path):
    box = Checkout(tmp_path, "refs/heads/q3-results")
    git(box.top, "fetch", "-q", str(box.code), "refs/heads/q3-results:refs/remotes/origin/q3-results")
    done = box.run("setup", code_repo=False)
    assert done.returncode == 0, done.stderr
    assert git(box.work / "code", "rev-parse", "HEAD") == box.code_commit


def test_a_paid_step_does_not_start_without_a_typed_yes(folder):
    asked = folder.run("pilot", YES="")
    assert asked.returncode != 0 and "not started" in asked.stderr
    assert folder.launches() == [] and folder.attempted() == []


def test_setup_takes_a_relative_code_repo(tmp_path):
    box = Checkout(tmp_path, "refs/heads/q3-results")
    done = box.run("setup", code_repo="code repo", cwd=tmp_path)
    assert done.returncode == 0, done.stderr
    assert git(box.work / "code", "rev-parse", "HEAD") == box.code_commit


def test_setup_refuses_a_work_folder_that_is_not_a_clone(tmp_path):
    box = Checkout(tmp_path, "refs/heads/q3-results")
    (box.work / "code").mkdir(parents=True)
    stuck = box.run("setup")
    assert stuck.returncode != 0 and "is not a clone" in stuck.stderr


def test_a_launch_records_the_script_commit_and_a_changed_script_is_refused(tmp_path):
    box = Checkout(tmp_path, "refs/heads/q3-results")
    assert box.run("setup").returncode == 0
    first = box.run("pilot", "kimi", YES="1")
    assert first.returncode == 0, first.stderr
    row = (box.top / "handoff" / "results" / "launches.tsv").read_text().splitlines()[0].split("\t")
    assert len(row) == 8 and row[4] == box.q3_commit and row[7] == git(box.top, "rev-parse", "HEAD")
    assert row[7] != box.q3_commit           # the script is from the later commit, the run from the pin
    log = (box.top / "handoff" / "launch-logs" / "pilot-kimi.log").read_text()
    assert "args: --backend worker --plans dev-accepted" in log and "started run_q3.py" in log
    with open(box.top / "handoff" / "run.sh", "a") as script:
        script.write("# edited\n")
    changed = box.run("pilot", "glm", YES="1")
    assert changed.returncode != 0 and "run.sh, COMMITS or remote_check.py differs" in changed.stderr
    assert len(box.launched()) == 1
    assert "pilot-glm" not in (box.top / "handoff" / "results" / "attempted.txt").read_text()


def test_extra_files_in_a_run_clone_are_seen_whatever_the_users_git_ignores(tmp_path):
    box = Checkout(tmp_path, "refs/heads/q3-results")
    assert box.run("setup").returncode == 0
    ignore = tmp_path / "global-ignore"
    ignore.write_text("stray.txt\n")
    (box.work / "q3" / "stray.txt").write_text("x\n")
    config = tmp_path / "gitconfig"
    config.write_text(f"[core]\n\texcludesFile = {ignore}\n")
    seen = box.run("pilot", "kimi", YES="1", GIT_CONFIG_GLOBAL=str(config))
    assert seen.returncode != 0 and "extra files" in seen.stderr
    assert not (tmp_path / "calls.txt").exists() or box.launched() == []


def test_a_dry_run_does_not_say_started(folder):
    dry = folder.run("pilot", DRY="1")
    assert dry.returncode == 0, dry.stderr
    assert "DRY: nothing was started" in dry.stdout and "started." not in dry.stdout
    assert folder.launches() == [] and folder.attempted() == []


def files_only_copy(clone: Path, to: Path) -> Path:
    """The clone as a Modal upload delivers it: every file, no empty folder."""
    for file in clone.rglob("*"):
        if file.is_file():
            (to / file.relative_to(clone)).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file, to / file.relative_to(clone))
    return to


def test_the_run_clones_are_still_git_checkouts_after_an_upload_drops_empty_folders(tmp_path):
    box = Checkout(tmp_path, "refs/heads/q3-results")
    assert box.run("setup").returncode == 0
    for name, commit in (("q3", box.q3_commit), ("code", box.code_commit)):
        sent = files_only_copy(box.work / name, tmp_path / f"sent-{name}")
        seen = subprocess.run(["git", f"--git-dir={sent / '.git'}", f"--work-tree={sent}",
                               "rev-parse", "HEAD"], capture_output=True, text=True)
        assert seen.stdout.strip() == commit, seen.stderr
        state = subprocess.run(["git", f"--git-dir={sent / '.git'}", f"--work-tree={sent}",
                                "status", "--porcelain"], capture_output=True, text=True)
        assert state.returncode == 0 and state.stdout.strip() == ""


def test_setup_repairs_clones_made_before_the_fix_and_no_launch_goes_out_before_it(tmp_path):
    box = Checkout(tmp_path, "refs/heads/q3-results")
    assert box.run("setup").returncode == 0
    # The clones as the first version of setup left them: nothing under .git/refs, never checked.
    for name in ("q3", "code"):
        (box.work / name / ".git" / "refs" / "heads" / "pinned").unlink()
        assert not [f for f in (box.work / name / ".git" / "refs").rglob("*") if f.is_file()]
    (box.work / "remote-check-ok").unlink()
    early = box.run("pilot", "kimi", YES="1")
    assert early.returncode != 0 and "setup again" in early.stderr
    assert not (tmp_path / "calls.txt").exists() or box.launched() == []
    assert not (box.top / "handoff" / "results" / "attempted.txt").exists()
    again = box.run("setup")
    assert again.returncode == 0 and "remote check passed" in again.stdout, again.stderr
    assert git(box.work / "q3", "status", "--porcelain") == ""
    late = box.run("pilot", "kimi", YES="1")
    assert late.returncode == 0, late.stderr
    assert len(box.launched()) == 1


def test_a_failed_check_on_modal_stops_setup_and_every_launch(tmp_path):
    box = Checkout(tmp_path, "refs/heads/q3-results")
    failed = box.run("setup", FAKE_CHECK="fail")
    assert failed.returncode != 0 and "check on Modal did not pass" in failed.stderr
    assert "setup done" not in failed.stdout and not (box.work / "remote-check-ok").exists()
    refused = box.run("pilot", "kimi", YES="1")
    assert refused.returncode != 0 and "setup again" in refused.stderr
    assert box.launched() == []


def test_a_check_passed_for_other_commits_does_not_count(folder):
    (folder.home / "work" / "remote-check-ok").write_text(f"{'1' * 40} {'2' * 40}\n")
    refused = folder.run("pilot", "kimi")
    assert refused.returncode != 0 and "setup again" in refused.stderr
    assert folder.launches() == [] and folder.attempted() == []


def test_a_clone_that_lost_its_branch_file_after_the_check_is_not_launched(tmp_path):
    box = Checkout(tmp_path, "refs/heads/q3-results")
    assert box.run("setup").returncode == 0
    for name in ("q3", "code"):            # as `git pack-refs` would leave it: refs/ holds no file
        (box.work / name / ".git" / "refs" / "heads" / "pinned").unlink()
    assert (box.work / "remote-check-ok").exists()
    refused = box.run("pilot", "kimi", YES="1")
    assert refused.returncode != 0 and "setup again" in refused.stderr
    assert box.launched() == []


def test_no_sail_session_before_the_writers_answered_from_inside_modal(tmp_path):
    box = Checkout(tmp_path, "refs/heads/q3-results")
    first = box.run("setup", FAKE_SECRET="no")          # the secret is made after setup
    assert first.returncode == 0 and "run setup again before the pilot" in first.stdout
    assert not (box.work / "remote-check-sail").exists()
    early = box.run("pilot", "kimi", YES="1")
    assert early.returncode != 0 and "have not answered from inside Modal" in early.stderr
    assert box.launched() == []
    context = box.run("context", "L2", YES="1")          # a session with no Sail writer may go
    assert context.returncode == 0, context.stderr
    assert box.run("setup").returncode == 0
    assert (box.work / "remote-check-sail").exists()
    late = box.run("pilot", "kimi", YES="1")
    assert late.returncode == 0, late.stderr
    calls = (tmp_path / "calls.txt").read_text().splitlines()
    assert [c for c in calls if c.startswith("env-check")] == ["env-check Q3_SAIL=unset",
                                                               "env-check Q3_SAIL=1"]


def test_fetch_says_which_pilot_attempt_the_rule_was_read_from(folder):
    folder.on_volume("writers-s1-pilot/kimi/run.log", ["remote: attempt 1 exit 1"])
    folder.on_volume("writers-s1-pilot-r2/kimi/run.log", ["remote: attempt 1 exit 0"])
    got = folder.run("fetch")
    assert got.returncode == 0, got.stderr
    assert "pilot writers-s1-pilot-r2/kimi (the newest attempt fetched):" in got.stdout
