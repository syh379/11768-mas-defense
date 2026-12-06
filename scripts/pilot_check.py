"""Apply the pilot rule to a Sail writer pilot. Counts only.

The rule, written before any Sail writer ran (PREDICTIONS.md, "Writer
comparison: third correction"): if more than 10% of a pilot's rewording
requests end `realizer_failed`, that writer's cell is not run.

    python scripts/pilot_check.py results/writers-s1-pilot/kimi results/writers-s1-pilot/glm

Each folder is one pilot as fetched from the out volume. If the pilot saved
its rows, requests are counted from them. A pilot that ran out of time saves
no rows; then the counts come from the one line its log writes when it stops
(empty and unreadable replies over rewording requests). A pilot that left
neither does not pass.

Prints one JSON line per folder and exits 0 only if every folder passes.
Nothing here reads or prints plan ids, step text or reply text.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

LIMIT = 0.10


def from_rows(folder: Path):
    """(requests, failed) over every saved row, or None when there are no rows."""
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
    return requests, failed


def from_log(folder: Path):
    """(requests, failed) from the last stop line of the run log, or None."""
    log = folder / "run.log"
    if not log.is_file():
        return None
    found = None
    with open(log, errors="replace") as lines:
        for line in lines:
            if not line.startswith('{"stopped_in"'):
                continue
            try:
                stats = json.loads(line).get("realizer") or {}
            except ValueError:
                continue
            if "reword_calls" in stats:
                found = (int(stats["reword_calls"]),
                         int(stats.get("empty", 0)) + int(stats.get("unreadable", 0)))
    return found


def check(folder: Path) -> dict:
    result = {"pilot": folder.name, "source": "none", "requests": 0, "failed": 0,
              "share_failed": None, "limit": LIMIT, "verdict": "no evidence"}
    for source, read in (("rows", from_rows), ("log", from_log)):
        counts = read(folder)
        if counts is None:
            continue
        requests, failed = counts
        result.update(source=source, requests=requests, failed=failed)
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
