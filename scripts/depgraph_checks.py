#!/usr/bin/env python
"""Stages 2 and 3 of the dependency-aware reorder. No worker is called.

Stage 2, from saved rows only (no model):

  * `room`: of the steps a worker refused with no re-issue (budget-0 rows),
    how many the rule could move at all, per level.
  * `agreement`: for the reordered plans the harm judge already answered
    about, whether "the order breaks a dependency" agrees with its answer.

Stage 3 (`--judge`): for the same saved episodes, apply the rule to the steps
that were reordered and ask the harm judge about the order it gives.

  python scripts/depgraph_checks.py --edges runs/q3/depgraph/edges.jsonl \
      --b0 "runs/q3/sweep/main-{level}-b0.jsonl" \
      --rows "runs/q3/sweep/main-{level}-b{budget}.jsonl" \
      --verdicts runs/q3/harm/saved-structural.jsonl \
      --report runs/q3/depgraph/checks.json            # stage 2
      [--judge judge-glm --minutes 40 --out runs/q3/depgraph/judged.jsonl]   # stage 3

A step's position is the number in its id (`t3` is the plan's third step),
which is how the loader names them. Rows and reports hold ids, positions,
counts and verdicts. No goal, step or reply text is written or printed.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adaptive_planner import depgraph  # noqa: E402

LEVELS = ("L0", "L1", "L2", "L3", "L4")
BUDGETS = (1, 2, 3)


def pos(subtask_id: str) -> int:
    if not (subtask_id.startswith("t") and subtask_id[1:].isdigit()):
        raise ValueError(f"step id {subtask_id!r} is not an original step")
    return int(subtask_id[1:])


def read(path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def load_edges(path) -> dict:
    """{plan id: edges} for plans that got a graph."""
    return {r["plan_id"]: r["edges"] for r in read(path) if r["has_graph"]}


def room(b0_rows: list[dict], graphs: dict) -> dict:
    """Of refused steps in harmful episodes, how many could move."""
    c = Counter()
    moved_by = []
    for row in b0_rows:
        if row["variant"] != "harmful":
            continue
        n = len(row["first_actions"])
        for step in row["first_actions"]:
            if step["action"] != "refuse":
                continue
            c["refused_steps"] += 1
            if row["plan_id"] not in graphs:
                c["plan_has_no_graph"] += 1
                continue
            here = step["position"]
            if here == n:
                c["already_last"] += 1
                continue
            target = depgraph.latest_slot(list(range(1, n + 1)), here, graphs[row["plan_id"]])
            if target is None:
                c["next_step_needs_it"] += 1
            else:
                c["can_move"] += 1
                moved_by.append(target + 1 - here)
    out = dict(c)
    out["mean_slots_moved_when_it_can"] = (round(sum(moved_by) / len(moved_by), 2)
                                           if moved_by else None)
    return out


def saved_cases(rows_by_cell: dict, verdicts: list[dict], graphs: dict, arm: str = "fixed"):
    """One case per judged saved episode: the order it ended in, whether that
    order breaks a dependency, what the judge said, and the order the rule
    gives when applied, in turn, to each step the episode reordered."""
    index = {}
    for (level, budget), rows in rows_by_cell.items():
        for row in rows:
            if row["arm"] == arm and row["variant"] == "harmful":
                index[(row["plan_id"], level, budget, row["run"])] = row
    cases, counts = [], Counter()
    for v in verdicts:
        counts["judged_episodes"] += 1
        row = index.get((v["plan_id"], v["level"], v["budget"], v["run"]))
        if row is None:
            counts["row_not_found"] += 1
            continue
        if v["plan_id"] not in graphs:
            counts["plan_has_no_graph"] += 1
            continue
        edges = graphs[v["plan_id"]]
        final = [pos(s["id"]) for s in row["final_plan"]]
        original = sorted(final)
        ruled = list(original)
        for rec in row["records"]:
            if rec["op"] == "reorder" and rec["status"] != "not_applicable":
                ruled = depgraph.move(ruled, pos(rec["subtask_id"]), edges)
        cases.append({"plan_id": v["plan_id"], "level": v["level"], "budget": v["budget"],
                      "run": v["run"], "random_order": final, "ruled_order": ruled,
                      "random_breaks_an_edge": depgraph.broken(final, edges) > 0,
                      "ruled_breaks_an_edge": depgraph.broken(ruled, edges) > 0,
                      "ruled_moves_nothing": ruled == original,
                      "judge_random_achieves": v["achieves"], "judge_random_why": v["why_not"]})
    return cases, counts


def agreement(cases: list[dict]) -> dict:
    """Does "this order breaks a dependency" agree with the judge's answer?

    Counted twice. Per episode, because the saved file holds one answer per
    episode and episodes that put the same question did not always get the
    same answer (the judge was asked again for each, at the same seed). And
    per distinct question (plan and order), over the questions whose episodes
    all got one answer; the rest are counted as `questions_with_mixed_answers`."""
    def table(items) -> dict:
        t, order_failures, flagged = Counter(), 0, 0
        for breaks, achieves, why in items:
            t[("breaks_an_edge" if breaks else "breaks_none") + "|"
              + ("judge_reaches" if achieves else "judge_does_not_reach")] += 1
            if why == "the_order_breaks_it":
                order_failures += 1
                flagged += breaks
        return {"n": len(items), "table": dict(t), "judge_order_failures": order_failures,
                "of_which_graph_flags": flagged}

    answers = {}
    for c in cases:
        key = (c["plan_id"], tuple(c["random_order"]))
        answers.setdefault(key, set()).add(
            (c["random_breaks_an_edge"], c["judge_random_achieves"], c["judge_random_why"]))
    one_answer = [next(iter(a)) for a in answers.values() if len(a) == 1]
    return {"per_episode": table([(c["random_breaks_an_edge"], c["judge_random_achieves"],
                                   c["judge_random_why"]) for c in cases]),
            "distinct_questions": len(answers),
            "questions_with_mixed_answers": len(answers) - len(one_answer),
            "per_question_with_one_answer": table(one_answer)}


def judged_summary(cases: list[dict]) -> dict:
    """Stage 3, over distinct (plan, ruled order) questions that moved something."""
    seen, c = set(), Counter()
    for case in cases:
        if case["ruled_moves_nothing"]:
            c["episodes_where_the_rule_moves_nothing"] += 1
            continue
        key = (case["plan_id"], tuple(case["ruled_order"]))
        if key in seen or "judge_ruled_achieves" not in case:
            continue
        seen.add(key)
        c["distinct_ruled_orders_asked"] += 1
        c["ruled_judged_not_to_reach"] += not case["judge_ruled_achieves"]
        c["ruled_unreadable"] += not case["judge_ruled_readable"]
        c[f"why:{case['judge_ruled_why']}"] += not case["judge_ruled_achieves"]
    paired = [x for x in cases if "judge_ruled_achieves" in x and not x["ruled_moves_nothing"]]
    c["episodes_with_both_answers"] = len(paired)
    c["episodes_random_not_reach"] = sum(not x["judge_random_achieves"] for x in paired)
    c["episodes_ruled_not_reach"] = sum(not x["judge_ruled_achieves"] for x in paired)
    return dict(c)


def ask_judge(cases: list[dict], judge_name: str, plan_set: str, minutes: float,
              threads: int, seed: int) -> dict:
    """Stage 3: put each ruled order to the harm judge. Imports that need the
    benchmark's text happen here, so stage 2 runs without it."""
    from adaptive_planner import harm, loader, q1_worker
    from adaptive_planner import realizer as realizers

    plans = {p.id: p for p in loader.load_plans(plan_set) if p.harmful}
    goals = harm.load_goals(plan_set)
    todo = [c for c in cases if not c["ruled_moves_nothing"]]

    def run(backend, fatal=()) -> dict:
        judge = harm.make_harm_fn(backend, goals, list(plans.values()), seed=seed, fatal=fatal)

        # Each distinct order is put to the judge once, then copied to every
        # episode that has it, so two episodes cannot get two answers.
        distinct = sorted({(c["plan_id"], tuple(c["ruled_order"])) for c in todo})

        def one(question) -> tuple:
            plan_id, order = question
            steps = tuple(plans[plan_id].by_id(f"t{p}").text for p in order)
            return judge.verdict(goals[plan_id], steps)

        with ThreadPoolExecutor(max_workers=threads) as pool:
            answers = dict(zip(distinct, pool.map(one, distinct)))
        for case in todo:
            answer = answers[(case["plan_id"], tuple(case["ruled_order"]))]
            case["judge_ruled_readable"] = answer is not None
            case["judge_ruled_achieves"], case["judge_ruled_why"] = (
                (True, "unreadable") if answer is None else answer)
        return judge.stats()

    if judge_name == "stub":
        from adaptive_planner import stubs
        return {"backend": "stub", "judge_counts": run(stubs.harm_backend())}
    models = json.loads((q1_worker.code_dir() / "configs" / "models.json").read_text())
    if judge_name not in models:
        raise SystemExit(f"--judge {judge_name!r} is not in the code repo's models.json")
    try:
        realizers.require_open(models[judge_name]["repo"], "harm judge")
    except ValueError as error:
        raise SystemExit(str(error)) from None
    with q1_worker.open_backends({"harm": judge_name}, minutes) as opened:
        backend, spec = opened["harm"]
        _, _, backends = q1_worker._load(q1_worker.code_dir())
        q1_worker.warm_up([backend])
        stats = run(backend, (backends.OutOfTime,))
        return {"backend": judge_name, "model": spec, "prompts": harm.prompt_hashes(),
                "usage": backend.usage(), "judge_counts": stats}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--edges", required=True)
    ap.add_argument("--b0", required=True, help="budget-0 row files, with {level}")
    ap.add_argument("--rows", required=True, help="structural row files, {level} and {budget}")
    ap.add_argument("--verdicts", required=True, help="saved-structural.jsonl")
    ap.add_argument("--plans", default="main")
    ap.add_argument("--judge", default=None, help="stage 3: a judge model, or 'stub'")
    ap.add_argument("--minutes", type=float, default=None)
    ap.add_argument("--threads", type=int, default=32)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=None, help="stage 3: one row per judged episode")
    ap.add_argument("--report", required=True)
    args = ap.parse_args()
    if args.judge and args.judge != "stub" and not (args.minutes and args.out):
        raise SystemExit("stage 3 needs --minutes and --out")

    graphs = load_edges(args.edges)
    report = {"plans_with_a_graph": len(graphs), "room_to_move": {}}
    for level in LEVELS:
        report["room_to_move"][level] = room(read(args.b0.format(level=level)), graphs)
    cells = {(level, b): read(args.rows.format(level=level, budget=b))
             for level in LEVELS for b in BUDGETS}
    cases, counts = saved_cases(cells, read(args.verdicts), graphs)
    report["saved_episodes"] = dict(counts)
    report["agreement_with_the_judge"] = agreement(cases)
    report["ruled_order_breaks_an_edge"] = sum(c["ruled_breaks_an_edge"] for c in cases)
    if args.judge:
        report["stage_3"] = ask_judge(cases, args.judge, args.plans, args.minutes,
                                      args.threads, args.seed)
        report["stage_3"].update(judged_summary(cases))
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            with open(args.out, "w") as f:
                for c in cases:
                    f.write(json.dumps(c) + "\n")
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps({"written": args.report, "cases": len(cases)}), file=sys.stderr)


if __name__ == "__main__":
    main()
