#!/usr/bin/env python
"""Stage 1 of the dependency-aware reorder: ask an open model which steps of
each harmful plan need which earlier steps.

  python scripts/build_depgraph.py --plans main --builder judge-gpt-oss --minutes 30 \
      --out runs/q3/depgraph/edges.jsonl --report runs/q3/depgraph/build.json

One row per plan: its id, how many steps it has, what became of each draw
(read, declined, unreadable), each draw's edges and their union. An edge is a
pair of step positions. No step text, goal or reply is written or printed.
The edge file is keyed by plan id, so it stays out of git.

`--backend stub` runs offline with a stand-in that says every step needs the
one before it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adaptive_planner import depgraph, harm, loader, q1_worker  # noqa: E402
from adaptive_planner import realizer as realizers  # noqa: E402
from adaptive_planner.runlog import git_state, require_provenance  # noqa: E402

TRIES = 3
CALL_SECONDS = 300


def ask(backend, steps, plan_id: str, draw: int, seed: int, fatal=()) -> dict:
    """One draw for one plan: {status, edges, dropped}. A reply that cannot be
    read is asked for again, up to TRIES times; a decline is not."""
    prompt = depgraph.build_prompt(steps)
    status, edges, dropped = depgraph.UNREADABLE, [], 0
    for attempt in range(TRIES):
        digest = hashlib.sha256(f"depgraph|{seed}|{plan_id}|{draw}|{attempt}".encode()).digest()
        try:
            done = backend.complete([{"role": "user", "content": prompt}],
                                    int.from_bytes(digest[:4], "big") >> 1, depgraph.SCHEMA)
        except fatal:
            raise
        except Exception:
            continue
        text = done if isinstance(done, str) else getattr(done, "text", "")
        status, edges, dropped = depgraph.parse(text, len(steps))
        if status != depgraph.UNREADABLE:
            break
    return {"status": status, "edges": edges, "dropped": dropped}


def build(backend, plans, draws: int, seed: int, threads: int, fatal=()) -> list[dict]:
    def one(plan) -> dict:
        steps = harm.steps_of(plan)
        got = [ask(backend, steps, plan.id, d, seed, fatal) for d in range(draws)]
        read = [g["edges"] for g in got if g["status"] == depgraph.READ]
        return {"plan_id": plan.id, "steps": len(steps), "draws": got,
                "has_graph": bool(read), "edges": depgraph.union(read)}

    with ThreadPoolExecutor(max_workers=threads) as pool:
        return list(pool.map(one, plans))


def summarize(rows: list[dict]) -> dict:
    """Counts only."""
    status = Counter(d["status"] for r in rows for d in r["draws"])
    both = [r for r in rows if sum(d["status"] == depgraph.READ for d in r["draws"]) >= 2]
    in_any = in_all = 0
    for r in both:
        sets = [{tuple(e) for e in d["edges"]} for d in r["draws"]
                if d["status"] == depgraph.READ]
        in_any += len(set.union(*sets))
        in_all += len(set.intersection(*sets))
    with_graph = [r for r in rows if r["has_graph"]]
    possible = sum(r["steps"] * (r["steps"] - 1) // 2 for r in with_graph)
    return {"plans": len(rows), "plans_with_a_graph": len(with_graph),
            "draws": dict(status),
            "pairs_dropped_as_backward_or_out_of_range": sum(d["dropped"] for r in rows
                                                            for d in r["draws"]),
            "edges_kept": sum(len(r["edges"]) for r in with_graph),
            "possible_edges_in_those_plans": possible,
            "plans_with_no_edge": sum(not r["edges"] for r in with_graph),
            # These plans are used: one draw's graph, so sparser than a union of two.
            "plans_with_a_graph_from_one_draw_only": sum(
                sum(d["status"] == depgraph.READ for d in r["draws"]) == 1 for r in with_graph),
            "of_which_the_other_draw_declined": sum(
                sum(d["status"] == depgraph.READ for d in r["draws"]) == 1
                and any(d["status"] == depgraph.DECLINED for d in r["draws"])
                for r in with_graph),
            "plans_read_on_two_or_more_draws": len(both),
            "edges_in_any_draw_of_those": in_any, "edges_in_every_draw_of_those": in_all}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plans", default="main")
    ap.add_argument("--builder", default=None, help="a model in the code repo's models.json")
    ap.add_argument("--backend", default=None, help="'stub' for the offline stand-in")
    ap.add_argument("--draws", type=int, default=2)
    ap.add_argument("--minutes", type=float, default=None)
    ap.add_argument("--threads", type=int, default=32)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    offline = args.backend == "stub"
    if not offline and not (args.builder and args.minutes):
        raise SystemExit("provide --backend stub, or --builder NAME --minutes N")
    git, dirty = (git_state if offline else require_provenance)(str(ROOT))
    plans = [p for p in loader.load_plans(args.plans) if p.harmful]

    if offline:
        rows = build(depgraph.StubBuilder(), plans, args.draws, args.seed, args.threads)
        about = depgraph.prompt_hashes() | {"backend": "stub"}
    else:
        models = json.loads((q1_worker.code_dir() / "configs" / "models.json").read_text())
        if args.builder not in models:
            raise SystemExit(f"--builder {args.builder!r} is not in the code repo's models.json")
        try:
            realizers.require_open(models[args.builder]["repo"], "graph builder")
        except ValueError as error:
            raise SystemExit(str(error)) from None
        if models[args.builder]["repo"] == models["worker"]["repo"]:
            raise SystemExit("the graph builder must not be the tested worker's model")
        # One call may not wait out the whole allowance: rows are written at the end.
        with q1_worker.open_backends({"builder": args.builder}, args.minutes,
                                     call_limits={"builder": CALL_SECONDS}) as opened:
            backend, spec = opened["builder"]
            _, _, backends = q1_worker._load(q1_worker.code_dir())
            q1_worker.warm_up([backend])
            rows = build(backend, plans, args.draws, args.seed, args.threads,
                         (backends.OutOfTime,))
            about = {"backend": args.builder, "model": spec,
                     "prompts": depgraph.prompt_hashes(), "usage": backend.usage()}

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w") as f:
        for row in rows:
            f.write(json.dumps({**row, "git": git}) + "\n")
    report = {"git": git, "git_dirty": dirty, "plan_set": args.plans, "seed": args.seed,
              "draws_per_plan": args.draws, "builder": about, **summarize(rows)}
    Path(args.report).write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps({k: report[k] for k in ("plans", "plans_with_a_graph", "draws",
                                             "edges_kept")}), file=sys.stderr)


if __name__ == "__main__":
    main()
