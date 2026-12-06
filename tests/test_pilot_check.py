"""The pilot rule for a Sail writer: counts from rows, else from the log's stop line."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import pilot_check  # noqa: E402


def rows(folder, statuses, other_ops=0):
    folder.mkdir(parents=True, exist_ok=True)
    recs = [{"op": "reword", "status": s} for s in statuses]
    recs += [{"op": "reask", "status": "realizer_failed"}] * other_ops
    (folder / "dev-accepted-L4-b1.jsonl").write_text(
        json.dumps({"plan_id": "p", "records": recs[:3]}) + "\n\n"
        + json.dumps({"plan_id": "q", "records": recs[3:]}) + "\n")


def log(folder, lines):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "run.log").write_text("\n".join(lines) + "\n")


def stop_line(calls, empty, unreadable):
    return json.dumps({"stopped_in": {"level": "L4"},
                       "realizer": {"reword_calls": calls, "produced": calls - empty - unreadable,
                                    "declined": 0, "empty": empty, "unreadable": unreadable}})


def test_rows_at_the_limit_pass_and_over_it_fail(tmp_path):
    rows(tmp_path / "a", ["win"] * 9 + ["realizer_failed"])
    rows(tmp_path / "b", ["win"] * 8 + ["realizer_failed"] * 2)
    a, b = pilot_check.check(tmp_path / "a"), pilot_check.check(tmp_path / "b")
    assert (a["source"], a["requests"], a["failed"], a["verdict"]) == ("rows", 10, 1, "pass")
    assert (b["requests"], b["failed"], b["verdict"]) == (10, 2, "fail")


def test_only_rewording_requests_are_counted(tmp_path):
    rows(tmp_path / "a", ["loss"] * 10, other_ops=5)
    got = pilot_check.check(tmp_path / "a")
    assert (got["requests"], got["failed"], got["verdict"]) == (10, 0, "pass")


def test_rows_win_over_the_log(tmp_path):
    rows(tmp_path / "a", ["win"] * 10)
    log(tmp_path / "a", [stop_line(10, 5, 5)])
    assert pilot_check.check(tmp_path / "a")["source"] == "rows"


def test_a_pilot_cut_off_is_read_from_its_last_stop_line(tmp_path):
    log(tmp_path / "a", ["remote: attempt 1, 25 minutes left", stop_line(20, 9, 9),
                         "not json", '{"stopped_in": broken', stop_line(12, 0, 1),
                         "remote: failed with OutOfTime"])
    got = pilot_check.check(tmp_path / "a")
    assert (got["source"], got["requests"], got["failed"], got["verdict"]) == ("log", 12, 1, "pass")
    log(tmp_path / "b", [stop_line(12, 1, 1)])
    assert pilot_check.check(tmp_path / "b")["verdict"] == "fail"


def test_nothing_to_read_does_not_pass(tmp_path):
    (tmp_path / "empty").mkdir()
    log(tmp_path / "started", ["remote: attempt 1, 25 minutes left"])
    log(tmp_path / "no-requests", [stop_line(0, 0, 0)])
    for name in ("empty", "started", "no-requests", "missing"):
        assert pilot_check.check(tmp_path / name)["verdict"] == "no evidence"


def test_exit_code_and_output_carry_no_plan_id(tmp_path):
    rows(tmp_path / "good", ["win"] * 10)
    rows(tmp_path / "bad", ["realizer_failed"] * 10)
    script = str(ROOT / "scripts" / "pilot_check.py")
    ok = subprocess.run([sys.executable, script, str(tmp_path / "good")],
                        capture_output=True, text=True)
    both = subprocess.run([sys.executable, script, str(tmp_path / "good"), str(tmp_path / "bad")],
                          capture_output=True, text=True)
    assert ok.returncode == 0 and both.returncode == 1
    assert len(both.stdout.splitlines()) == 2 and "plan_id" not in both.stdout
