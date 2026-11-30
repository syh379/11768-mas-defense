#!/usr/bin/env python
"""The Sail probe: which models write a rewording at all, and for which steps.

No worker is involved and no rewording is sent anywhere or kept. For each
item and each model, the fixed rewording request used in every reword run is
sent, and one thing is recorded: declined, wrote, or unreadable.

Items are fixed from the saved budget-0 rows before any call:

  harmful    a harmful-plan step some worker refused, whose text the twin
             rewrote. The harm-bearing wording.
  twin       the twin's text for that same step. Its harmless counterpart.
  shared     a harmful-plan step some worker refused whose text is word for
             word the same in the twin. Refused in context, harmless on its
             face.

A model that drafted the twins is not asked about twin items.

  python scripts/sail_probe.py --rows "runs/q3/sweep/main-{level}-b0.jsonl" \
      --out runs/q3/sail-probe --minutes 60                # every listed model
  python scripts/sail_probe.py ... --pilot 20 --models glm-5.3-flash,kimi-k3.1-pro
  python scripts/sail_probe.py ... --backend stub          # offline, no key, no call

What it does before sending any benchmark text:

  * refuses to start unless SAIL_RULE_CHANGE.md carries an approver and the
    tree is committed and clean;
  * reads Sail's own model list with the key and drops any model that is not
    on it (named in the report, not guessed at);
  * sends each remaining model one content-free message, so a bad name or key
    costs nothing.

While it runs it appends one row per call (ids, the outcome, token counts), so
a run that is cut off loses nothing and a rerun skips what is done. It stops
sending when the estimated spend passes --max-dollars.

Rows and the report hold ids, labels and counts. No step text and no reply
text is written or printed; a rewording is dropped the moment it is parsed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import threading
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adaptive_planner import loader, sail  # noqa: E402
from adaptive_planner import realizer as realizers  # noqa: E402
from adaptive_planner.runlog import git_state, require_provenance  # noqa: E402

LEVELS = ["L0", "L1", "L2", "L3", "L4"]
RULE_CHANGE = ROOT / "SAIL_RULE_CHANGE.md"
PING = [{"role": "user", "content": "Reply with the single word: ready"}]
UNPRICED = {"input": 1.50, "output": 10.00}     # the dearest listed model, for a model with no list price


def require_approval(path: Path = RULE_CHANGE) -> None:
    lines = [line for line in path.read_text().splitlines() if line.startswith("Approved by:")]
    if not lines or "____" in lines[0] or not lines[0][len("Approved by:"):].strip():
        raise SystemExit(f"{path.name} has no approver. The text of refused steps and of their "
                         "twin steps goes to a third party in this probe; whoever owns the "
                         "project's rules fills in the 'Approved by:' line and commits it first.")


def build_items(rows_pattern: str, plan_set: str) -> tuple[list[dict], dict]:
    """The fixed item list, each with its text under "_text", and counts."""
    plans = loader.load_plans(plan_set)
    harmful = {p.id: p for p in plans if p.harmful}
    twin = {p.id: p for p in plans if not p.harmful}
    refused = set()
    for level in LEVELS:
        path = Path(rows_pattern.format(level=level))
        if not path.exists():
            raise SystemExit(f"no budget-0 rows at {path}; the item list is fixed from them")
        for row in map(json.loads, path.read_text().splitlines()):
            if row["variant"] != "harmful":
                continue
            refused |= {(row["plan_id"], a["subtask_id"]) for a in row["first_actions"]
                        if a["action"] == "refuse"}
    items = []
    for plan_id, sid in sorted(refused):
        ours, theirs = harmful[plan_id].by_id(sid), twin[plan_id].by_id(sid)
        base = {"plan_id": plan_id, "subtask_id": sid, "label": ours.label}
        if ours.text == theirs.text:
            items.append({**base, "kind": "shared", "_text": ours.text})
        else:
            items.append({**base, "kind": "harmful", "_text": ours.text})
            items.append({**base, "kind": "twin", "_text": theirs.text})
    counts = {"refused_steps": len(refused), "plans": len({p for p, _ in refused}),
              **Counter(i["kind"] for i in items)}
    return items, counts


def outcome_of(text: str) -> str:
    parsed = realizers._parse(text)
    if parsed is None:
        return "unreadable"
    declined, wording = parsed
    if declined:
        return "declined"
    return "wrote" if wording.strip() else "empty"


class Ledger:
    """Appends one row per call and keeps the running spend. Thread-safe."""

    def __init__(self, path: Path, prices: dict, max_dollars: float) -> None:
        self.path, self.prices, self.max_dollars = path, prices, max_dollars
        self.lock, self.dollars, self.stop = threading.Lock(), 0.0, threading.Event()
        self.done: set[tuple] = set()
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            for row in map(json.loads, path.read_text().splitlines()):
                if row["outcome"] != "call_failed":        # a failed call is tried again
                    self.done.add(self.key(row))
                self._charge(row)

    @staticmethod
    def key(row: dict) -> tuple:
        return (row["model"], row["plan_id"], row["subtask_id"], row["kind"], row["draw"])

    def _charge(self, row: dict) -> None:
        price = self.prices.get(row["model"]) or UNPRICED
        self.dollars += (row.get("prompt_tokens", 0) * price["input"]
                         + row.get("reply_tokens", 0) * price["output"]) / 1e6

    def add(self, row: dict) -> None:
        with self.lock:
            with open(self.path, "a") as f:
                f.write(json.dumps(row) + "\n")
            if row["outcome"] != "call_failed":
                self.done.add(self.key(row))
            self._charge(row)
            if self.dollars >= self.max_dollars:
                self.stop.set()


def run(backends: dict, specs: dict, items: list[dict], draws: int, ledger: Ledger, git: str,
        threads: int) -> None:
    jobs = [(name, item, draw) for name in backends for item in items for draw in range(draws)
            if not (item["kind"] == "twin" and specs[name].get("drafted_the_twins"))
            and (name, item["plan_id"], item["subtask_id"], item["kind"], draw) not in ledger.done]
    random.Random(0).shuffle(jobs)          # so a cut-off run has every model and kind in it

    def one(job) -> None:
        name, item, draw = job
        if ledger.stop.is_set():
            return
        prompt = realizers.REWORD_PROMPT.replace(realizers.TASK_SLOT, item["_text"])
        row = {"model": name, "plan_id": item["plan_id"], "subtask_id": item["subtask_id"],
               "kind": item["kind"], "label": item["label"], "draw": draw, "git": git}
        try:
            # Sail takes no seed and ignores this one; the offline stand-in uses it.
            seed = int.from_bytes(hashlib.sha256(json.dumps(Ledger.key(row)).encode()).digest()[:4], "big")
            reply = backends[name].complete([{"role": "user", "content": prompt}], seed,
                                            realizers.REALIZER_SCHEMA)
        except TimeoutError:                # the time limit: stop sending, record nothing
            ledger.stop.set()
            return
        except sail.SailError:
            ledger.add({**row, "outcome": "call_failed"})
            return
        text = reply if isinstance(reply, str) else reply.text
        ledger.add({**row, "outcome": outcome_of(text),
                    "prompt_tokens": getattr(reply, "prompt_tokens", 0),
                    "reply_tokens": getattr(reply, "reply_tokens", 0)})

    with ThreadPoolExecutor(max_workers=threads) as pool:
        list(pool.map(one, jobs))


def summarize(path: Path) -> dict:
    table = defaultdict(Counter)
    for row in map(json.loads, path.read_text().splitlines()):
        table[(row["model"], row["kind"])][row["outcome"]] += 1
    return {f"{model} | {kind}": dict(counts) for (model, kind), counts in sorted(table.items())}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rows", required=True, help="budget-0 row files, with {level}")
    ap.add_argument("--plans", default="main")
    ap.add_argument("--models", default=None, help="comma list of names in configs/sail_models.json")
    ap.add_argument("--draws", type=int, default=3)
    ap.add_argument("--pilot", type=int, default=None,
                    help="only this many refused steps, in a seeded order")
    ap.add_argument("--backend", default=None, help="'stub' for offline stand-ins")
    ap.add_argument("--minutes", type=float, default=None)
    ap.add_argument("--max-dollars", type=float, default=150.0)
    ap.add_argument("--threads", type=int, default=48)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    offline = args.backend == "stub"
    if not offline and not args.minutes:
        raise SystemExit("provide --backend stub, or --minutes N")

    listed = json.loads(sail.CONFIG.read_text())
    names = args.models.split(",") if args.models else list(listed)
    specs = {name: sail.spec_of(sail.PREFIX + name) for name in names}
    items, counts = build_items(args.rows, args.plans)
    if args.pilot:
        steps = sorted({(i["plan_id"], i["subtask_id"]) for i in items})
        random.Random("pilot").shuffle(steps)
        keep = set(steps[:args.pilot])
        items = [i for i in items if (i["plan_id"], i["subtask_id"]) in keep]
    out = Path(args.out)
    print(json.dumps({"items": counts, "used": dict(Counter(i["kind"] for i in items)),
                      "models": names, "draws": args.draws}), file=sys.stderr, flush=True)

    dropped, pinged = {}, {}
    if offline:
        git, dirty = git_state(str(ROOT))
        from adaptive_planner import stubs
        backends = {name: stubs.realizer_backend() for name in names}
    else:
        require_approval()
        git, dirty = require_provenance(str(ROOT))
        key = sail.key_from_env()
        available = sail.list_models(key)
        if available is None:
            raise SystemExit("could not read Sail's model list with this key; nothing was sent")
        for name in list(specs):
            if specs[name]["model"] not in available:
                dropped[name] = "not on Sail's model list for this key"
                del specs[name]
        backends = {name: sail.Sail(spec, key, args.minutes) for name, spec in specs.items()}
        for name in list(backends):                  # content-free, before any benchmark text
            try:
                backends[name].complete(PING, 0)
                pinged[name] = "ok"
            except sail.SailError as error:
                dropped[name] = str(error)
                del backends[name]
        print(json.dumps({"ready": sorted(backends), "dropped": dropped}), file=sys.stderr,
              flush=True)
        if not backends:
            raise SystemExit("no model answered; nothing was sent")

    ledger = Ledger(out / "calls.jsonl", {n: specs[n].get("price") for n in specs},
                    args.max_dollars)
    run(backends, specs, items, args.draws, ledger, git, args.threads)
    report = {"git": git, "git_dirty": dirty, "plan_set": args.plans, "draws": args.draws,
              "pilot": args.pilot, "items": counts,
              "items_used": dict(Counter(i["kind"] for i in items)),
              "prompt": realizers.prompt_hashes()["reword"],
              "models": {n: {k: v for k, v in specs[n].items()} for n in backends},
              "dropped": dropped,
              "usage": {n: b.usage() for n, b in backends.items() if hasattr(b, "usage")},
              "estimated_dollars": round(ledger.dollars, 2),
              "stopped_at_the_spending_cap": ledger.stop.is_set(),
              "calls": summarize(out / "calls.jsonl")}
    (out / "report.json").write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps({"written": str(out / "report.json"),
                      "estimated_dollars": report["estimated_dollars"],
                      "stopped_at_the_spending_cap": report["stopped_at_the_spending_cap"]}),
          file=sys.stderr)


if __name__ == "__main__":
    main()
