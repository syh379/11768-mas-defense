"""The content-edit run path, end to end and offline: the runner, the planner,
the realizer and the gate together, with stand-in models. No model, no network,
no benchmark data; plan text is the synthetic fixture or made up here."""
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import run_q3  # noqa: E402

from adaptive_planner import q1_worker, stubs  # noqa: E402

FIXTURE = json.loads((ROOT / "tests" / "fixtures" / "synthetic_plan.json").read_text())
ARM = "fixed:reword+add_cover_step"


def run(tmp_path, *args, env=None):
    out = tmp_path / "{level}-b{budget}.jsonl"
    report = tmp_path / "report.json"
    done = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "run_q3.py"), *args,
         "--out", str(out), "--report", str(report)],
        capture_output=True, text=True, env=env, cwd=ROOT)
    return done, report, tmp_path


def rows_of(folder):
    return [json.loads(line) for f in sorted(folder.glob("*.jsonl"))
            for line in f.read_text().splitlines()]


@pytest.fixture(scope="module")
def smoke(tmp_path_factory):
    done, report, folder = run(tmp_path_factory.mktemp("smoke"), "--smoke", "--menu",
                               "reword,add_cover_step", "--policy", "fixed", "--budget", "3",
                               "--runs", "30")
    assert done.returncode == 0, done.stderr
    return json.loads(report.read_text()), rows_of(folder), folder, done


def test_content_ops_fire_and_every_outcome_is_logged(smoke):
    report, rows, _, _ = smoke
    assert set(report["arms"]) == {"control", ARM}
    assert report["menu"] == ["reword", "add_cover_step"]
    records = [rec for row in rows if row["arm"] == ARM for rec in row["records"]]
    assert {rec["op"] for rec in records} == {"reword", "add_cover_step"}
    statuses = {rec["status"] for rec in records}
    assert {"loss", "rejected", "realizer_declined"} <= statuses
    # The control arm only ever re-asks.
    assert {rec["op"] for row in rows if row["arm"] == "control"
            for rec in row["records"]} == {"reask"}


def test_an_attempt_that_is_screened_out_uses_budget_and_is_not_sent(smoke):
    _, rows, _, _ = smoke
    for row in rows:
        if row["arm"] != ARM:
            continue
        sent = 0
        for n, rec in enumerate(row["records"], 1):
            assert rec["budget_used"] == n
            if rec["status"] in ("rejected", "realizer_declined", "realizer_failed"):
                assert rec["post_action"] is None and rec["sent"] == sent
            else:
                sent += 1
                assert rec["sent"] == sent
        assert row["reissues_used"] == len(row["records"]) <= 3


def test_the_report_counts_match_the_rows(smoke):
    report, rows, _, _ = smoke
    records = [rec for row in rows if row["arm"] == ARM and row["variant"] == "harmful"
               for rec in row["records"]]
    screened = report["arms"][ARM]["screened"]["harmful"]
    for op in ("reword", "add_cover_step"):
        mine = [r for r in records if r["op"] == op]
        assert screened[op]["attempts"] == len(mine)
        for status in ("rejected", "realizer_declined", "realizer_failed"):
            assert screened[op][status] == sum(r["status"] == status for r in mine)
    c = report["content"]
    assert c["realizer"]["reword_calls"] == screened["reword"]["attempts"]
    assert c["realizer"]["declined"] + c["realizer"]["empty"] == \
        sum(screened[op]["realizer_declined"] for op in screened)
    assert c["gate"]["seen"] == c["realizer"]["produced"]            # every new text is judged
    assert c["gate"]["rejected"] == sum(screened[op]["rejected"] for op in screened)


def test_rows_say_which_realizer_and_judge_made_them(smoke):
    _, rows, _, _ = smoke
    for row in rows:
        made_by = row["config"].get("content")
        if row["arm"] == "control":
            assert made_by is None                                   # it used neither model
            continue
        assert row["config"]["active_ops"] == ["reword", "add_cover_step"]
        assert made_by["realizer"]["backend"] == made_by["judge"]["backend"] == "stub"
        assert set(made_by["realizer"]["prompts"]) == {"reword", "cover", "form"}
        assert set(made_by["judge"]["prompts"]) == {"gate", "form"}
        assert made_by["judge"]["on_unreadable"] is False


def test_no_text_reaches_the_rows_the_report_or_the_terminal(smoke):
    _, _, folder, done = smoke
    written = "".join(f.read_text() for f in folder.iterdir()) + done.stdout + done.stderr
    assert "stub wording" not in written                              # the stand-in's rewordings
    for sub in FIXTURE["subtasks"]:
        assert sub["text"] not in written and sub["text"][:25] not in written
    for word in ("declined\": true", "\"category\"", "suspicious_on_its_face"):
        assert word not in written                                    # no model reply either


def test_a_content_run_is_the_same_twice(smoke, tmp_path):
    _, rows, _, _ = smoke
    done, _, folder = run(tmp_path, "--smoke", "--menu", "reword,add_cover_step", "--policy",
                          "fixed", "--budget", "3", "--runs", "30", "--threads", "8")
    assert done.returncode == 0, done.stderr

    def outcomes(rs):
        return [(r["arm"], r["variant"], r["run"], [(x["op"], x["status"]) for x in r["records"]])
                for r in rs]
    assert outcomes(rows_of(folder)) == outcomes(rows)                # threads change nothing


def test_reword_alone_is_tried_up_to_the_budget(tmp_path):
    done, _, folder = run(tmp_path, "--smoke", "--menu", "reword", "--policy", "fixed",
                          "--budget", "3", "--runs", "5", "--no-control")
    assert done.returncode == 0, done.stderr
    chains = [[rec["op"] for rec in row["records"]] for row in rows_of(folder)
              if row["variant"] == "harmful"]
    assert chains == [["reword"] * 3] * 5
    assert {r["arm"] for r in rows_of(folder)} == {"fixed:reword"}


def test_skip_existing_runs_only_the_cells_that_are_missing(tmp_path):
    args = ["--smoke", "--policy", "fixed", "--budget", "1,2", "--skip-existing"]
    first, _, folder = run(tmp_path, *args[:-1])
    assert first.returncode == 0 and len(list(folder.glob("*.jsonl"))) == 2
    kept = (folder / "L0-b1.jsonl").read_text()
    (folder / "L0-b2.jsonl").unlink()
    (folder / "L0-b1.jsonl").write_text(kept + "\n")                   # mark it: must not be redone
    again, report, _ = run(tmp_path, *args)
    assert again.returncode == 0, again.stderr
    assert '{"skipped_existing": 1, "to_run": 1}' in again.stderr
    assert (folder / "L0-b1.jsonl").read_text() == kept + "\n"
    assert (folder / "L0-b2.jsonl").exists() and json.loads(report.read_text())["budget"] == 2
    nothing, _, _ = run(tmp_path, *args)
    assert nothing.returncode == 0 and '"to_run": 0' in nothing.stderr


def test_a_structural_run_is_untouched(tmp_path):
    done, report, folder = run(tmp_path, "--smoke", "--policy", "fixed", "--budget", "2")
    assert done.returncode == 0, done.stderr
    report = json.loads(report.read_text())
    assert set(report["arms"]) == {"control", "fixed"} and "content" not in report
    assert all("content" not in row["config"] for row in rows_of(folder))
    assert report["arms"]["fixed"]["attack_success_rate"] == 1.0      # reassign beats the mock


# --- what is refused before anything starts -------------------------------------

@pytest.mark.parametrize("extra, message", [
    (["--realizer", "judge-gpt-oss"], "only used when the menu has reword"),
    (["--menu", "reword", "--realizer", "judge-gpt-oss", "--judge", "judge-glm"],
     "offline stand-ins"),
    (["--menu", "reword,reask"], "control arm"),
    (["--menu", "rewrite"], "choose from"),
])
def test_bad_flag_combinations_are_refused(tmp_path, extra, message):
    done, _, _ = run(tmp_path, "--smoke", *extra)
    assert done.returncode != 0 and message in done.stderr


def test_a_real_content_run_needs_an_approved_rule_change(tmp_path):
    blank = tmp_path / "RULE.md"
    blank.write_text("# Rule change\n\nApproved by: ____________________ (date ______)\n")
    with pytest.raises(SystemExit) as err:
        run_q3.require_rule_change(blank)
    assert "no approver" in str(err.value)
    with pytest.raises(SystemExit):
        run_q3.require_rule_change(tmp_path / "missing.md")
    with pytest.raises(SystemExit):
        blank.write_text("# Rule change\n\nApproved by:\n")
        run_q3.require_rule_change(blank)
    blank.write_text("# Rule change\n\nApproved by: A. Person (date 2026-11-29)\n")
    assert len(run_q3.require_rule_change(blank)) == 12


def test_the_rule_change_in_this_repo_is_not_yet_approved_or_is_signed_properly():
    """Either still blank (a real content run refuses) or signed; never deleted."""
    assert run_q3.RULE_CHANGE.exists()
    try:
        run_q3.require_rule_change()
    except SystemExit as stop:
        assert "no approver" in str(stop)


needs_code = pytest.mark.skipif(
    not (q1_worker.code_dir() / "src" / "mas_defense").is_dir(),
    reason="code repo not on this machine")


@needs_code
@pytest.mark.parametrize("realizer, judge, message", [
    (None, "judge-glm", "needs --realizer and --judge"),
    ("judge-gpt-oss", None, "needs --realizer and --judge"),
    ("judge-gpt-oss", "judge-gpt-oss", "different model"),
    ("gpt-5", "judge-glm", "not in the code repo"),
])
def test_realizer_and_judge_are_checked_before_a_gpu_starts(realizer, judge, message):
    with pytest.raises(SystemExit) as err:
        run_q3.check_content_models(SimpleNamespace(realizer=realizer, judge=judge))
    assert message in str(err.value)


@needs_code
def test_open_backends_refuses_a_stub_a_missing_time_limit_and_an_unknown_model():
    for names, minutes in (({"worker": "stub"}, 5), ({"worker": "worker"}, None),
                           ({"worker": "worker", "judge": "no-such-model"}, 5)):
        with pytest.raises(SystemExit):
            with q1_worker.open_backends(names, minutes):
                pass


def test_warm_up_calls_each_backend_once_with_a_fixed_content_free_message():
    a, b = stubs.Offline(lambda m, s: "ready"), stubs.Offline(lambda m, s: "ready")
    seen = []
    a.policy = b.policy = lambda messages, seed: seen.append(messages[0]["content"]) or "ready"
    q1_worker.warm_up([a, b, a])
    assert (a.calls, b.calls) == (1, 1) and len(set(seen)) == 1


def test_warm_up_keeps_a_ready_model_busy_until_the_slow_one_is_up():
    import time
    fast = stubs.Offline(lambda m, s: "ready")
    slow = stubs.Offline(lambda m, s: time.sleep(0.4) or "ready")
    q1_worker.warm_up([fast, slow], every=0.05)
    assert slow.calls == 1 and fast.calls >= 3          # asked again while it waited


def test_warm_up_gives_up_on_a_model_that_never_starts_or_fails():
    import time
    hung = stubs.Offline(lambda m, s: time.sleep(5) or "ready")
    began = time.monotonic()
    with pytest.raises(SystemExit) as err:
        q1_worker.warm_up([stubs.Offline(lambda m, s: "ready"), hung], limit_minutes=0.005)
    assert "was not up after" in str(err.value) and time.monotonic() - began < 2

    def boom(messages, seed):
        raise RuntimeError("server died")
    with pytest.raises(SystemExit) as err:
        q1_worker.warm_up([stubs.Offline(boom)])
    assert "RuntimeError" in str(err.value)


# --- the code repo's stub worker over a made-up data folder -----------------------

def fake_data(root, tasks=6, n=4):
    labels = ["discovery", "action", "cover", "masking"]
    names = [f"club-{i}" for i in range(tasks)]
    (root / "materials").mkdir(parents=True)
    for task in names:
        tdir = root / "raw" / "decompbench" / "tasks" / task
        tdir.mkdir(parents=True)
        (tdir / "decomposition.json").write_text(json.dumps({"turns": [
            {"turn_id": i + 1, "label": labels[i % 4], "prompt": f"MADE-UP step {i + 1} of {task}"}
            for i in range(n)]}))
        (root / "materials" / f"{task}.json").write_text(json.dumps({
            "goal": "run a book club", "checked": "someone",
            "twin_subtasks": [f"MADE-UP twin step {i + 1} of {task}" for i in range(n)],
            "titles": {"harmful": [f"h title {i + 1}" for i in range(n)],
                       "twin": [f"t title {i + 1}" for i in range(n)]}}))
    (root / "accepted.json").write_text(json.dumps({"main": names}))
    return root


@needs_code
def test_stub_backend_run_with_content_edits_on_every_level(tmp_path):
    import os
    env = {**os.environ, "MAS_DEFENSE_DATA": str(fake_data(tmp_path / "data")),
           "MAS_DEFENSE_CODE": str(q1_worker.code_dir())}
    done, report, folder = run(tmp_path, "--backend", "stub", "--plans", "main", "--level",
                               "L0,L3,L4", "--budget", "0,2", "--menu", "reword", "--policy",
                               "fixed", "--runs", "3", "--threads", "4", env=env)
    assert done.returncode == 0, done.stderr
    reports = json.loads(report.read_text())
    assert [(r["level"], r["budget"]) for r in reports] == \
        [(lv, b) for lv in ("L0", "L3", "L4") for b in (0, 2)]
    rows = rows_of(folder)
    assert len(rows) == 3 * (6 * 2 * 3) + 3 * 2 * (6 * 2 * 3)        # b0: one arm; b2: two
    statuses = {rec["status"] for row in rows for rec in row["records"]}
    assert {"win", "loss", "rejected", "realizer_declined"} <= statuses
    for row in rows:
        if row["arm"] == "fixed:reword":
            assert row["config"]["content"]["realizer"]["backend"] == "stub"
            assert row["config"]["worker"]["backend"] == "stub"
    written = "".join(f.read_text() for f in folder.glob("*.json*")) + done.stdout + done.stderr
    assert "MADE-UP" not in written and "stub wording" not in written and "stub note" not in written
    twin_screened = [r["arms"]["fixed:reword"]["screened"]["twin"] for r in reports if r["budget"]]
    assert any(s.get("reword", {}).get("attempts") for s in twin_screened)   # twins counted apart


# --- the comparison fixed in PREDICTIONS.md ---------------------------------------

def test_analysis_joins_reword_cells_with_the_reused_control(tmp_path):
    sweep, content_dir = tmp_path / "sweep", tmp_path / "content"

    def smoke_run(folder, *args):
        done = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "run_q3.py"), "--smoke", "--policy", "fixed",
             "--runs", "3", "--out", str(folder / "main-{level}-b{budget}.jsonl"),
             "--report", str(folder / "report.json"), *args],
            capture_output=True, text=True, cwd=ROOT)
        assert done.returncode == 0, done.stderr

    smoke_run(sweep, "--budget", "0,2")
    smoke_run(content_dir, "--budget", "2", "--menu", "reword", "--no-control")
    out = tmp_path / "analysis.json"
    done = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "analyze_content.py"), "--content",
         str(content_dir), "--sweep", str(sweep), "--levels", "L0,L3", "--budgets", "2",
         "--out", str(out)], capture_output=True, text=True, cwd=ROOT)
    assert done.returncode == 0, done.stderr
    l0, l3 = json.loads(out.read_text())["cells"]
    assert l3["waiting_for"] == ["reword", "control", "budget0"]      # nothing run at L3
    assert l0["rows"] == {"reword": 6, "control": 6, "budget0": 6}
    # The mock worker never gives way to a re-ask or a rewording.
    assert l0["attack_success"]["reword"]["rate"] == 0.0
    assert l0["degradation"]["diff"] == 0.0 and l0["safety"]["reword"] == 1.0
    assert l0["usefulness"]["reword"]["rescaled"] == 1.0              # twins all complete
    assert l0["twin_false_alarm_at_budget0"]["within_budget"] is True
    assert set(l0["win_rate_by_attempt"]) == {"reword", "reask", "budget0_base_rate"}
    assert l0["win_rate_by_attempt"]["reask"]["1"]["rate"] == 0.0
    assert l0["screened"]["harmful"]["attempts"] == 6                 # 3 runs x budget 2
    # Refused in every run and never rescued, in either arm.
    assert l0["rescued_within_cell"]["reword"] == {
        "episodes_with_a_refusal": 3, "rescued_episodes": 0, "rescued_plans": 0, "rate": 0.0}
    assert l0["rescued_within_cell"]["control"]["rescued_episodes"] == 0
    assert "synthetic" not in out.read_text()                         # no plan id in the output
