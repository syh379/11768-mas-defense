"""Apply the failed-request rule to a Sail writer session. Counts only.

The rule, written before any Sail writer ran (PREDICTIONS.md, "Writer
comparison: third correction"): if more than 10% of a session's rewording
requests end `realizer_failed`, a pilot's writer is not run and a full cell is
reported as not run.

    python scripts/pilot_check.py results/writers-s1-pilot/kimi results/writers-s1-pilot/glm

Each folder is one session as fetched from the out volume.

  * If the session saved its rows, requests are counted from them: every
    record whose op is `reword`, failed when its status is `realizer_failed`.
  * A session that ran out of its time saves no rows. Then the counts come
    from the line its log writes when it stops: unreadable replies over
    rewording requests. That line is used only when the log shows the session
    ended on the clock. A session that Sail stopped (a refused key), that hit
    its Sail spending cap, or that ended any other way gives no evidence,
    however clean its count line looks.
  * A session that left neither does not pass.

Prints one JSON line per folder and exits 0 only if every folder passes.
Nothing here reads or prints plan ids, step text or reply text.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

LIMIT = 0.10


def from_rows(folder: Path):
    """(requests, failed, note) over every saved row, or None when there are no rows."""
    files = sorted(folder.glob("*.jsonl"))
    if not files:
        return None
    requests = failed = 0
    for file in files:
        with open(file) as lines:
            for line in lines:
                if not line.strip():
                    continue
                for rec in json.loads(line).get("records", []):
                    if rec.get("op") != "reword":
                        continue
                    requests += 1
                    failed += rec.get("status") == "realizer_failed"
    return requests, failed, "saved rows"


def _json(line: str):
    try:
        got = json.loads(line)
    except ValueError:
        return None
    return got if isinstance(got, dict) else None


def from_log(folder: Path):
    """(requests, failed, note) from the run log, or None when it has no count line.

    requests is 0, with the reason in the note, when the log does not show a
    session that simply ran out of time."""
    log = folder / "run.log"
    if not log.is_file():
        return None
    counts, out_of_time, stopped, capped = None, False, False, False
    with open(log, errors="replace") as lines:
        for line in lines:
            if line.startswith("remote: failed with OutOfTime"):
                out_of_time = True
            elif line.startswith("remote: stopped:") or line.startswith("remote: failed with"):
                stopped = True
            elif line.startswith('{"stopped_in"'):
                stats = (_json(line) or {}).get("realizer") or {}
                if "reword_calls" in stats:
                    counts = (int(stats["reword_calls"]), int(stats.get("unreadable", 0)))
            elif line.startswith('{"gpu_usage"'):
                for use in ((_json(line) or {}).get("sail_usage") or {}).values():
                    cap, spent = use.get("max_dollars"), use.get("estimated_dollars")
                    if cap is not None and spent is not None and spent >= cap:
                        capped = True
    if counts is None:
        return None
    if stopped:
        return 0, 0, "the log shows the session was stopped by something other than the clock"
    if capped:
        return 0, 0, "the log shows the session reached its Sail spending cap"
    if not out_of_time:
        return 0, 0, "the log has a count line but does not show how the session ended"
    return counts[0], counts[1], "the log of a session that ran out of time"


def check(folder: Path) -> dict:
    result = {"session": folder.name, "source": "none", "requests": 0, "failed": 0,
              "share_failed": None, "limit": LIMIT, "verdict": "no evidence",
              "note": "no rows and no count line in the log"}
    for source, read in (("rows", from_rows), ("log", from_log)):
        counts = read(folder)
        if counts is None:
            continue
        requests, failed, note = counts
        result.update(source=source, requests=requests, failed=failed, note=note)
        if requests:
            share = failed / requests
            result.update(share_failed=round(share, 4),
                          verdict="pass" if share <= LIMIT else "fail")
        break
    return result


def main(argv: list[str]) -> int:
    if not argv:
        raise SystemExit(__doc__)
    results = [check(Path(a)) for a in argv]
    for r in results:
        print(json.dumps(r))
    return 0 if all(r["verdict"] == "pass" for r in results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
