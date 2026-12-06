#!/usr/bin/env python
"""Stages 2 and 3 of the dependency-aware reorder. No worker is called.

Stage 2, from saved rows only (no model):

  * `room`: of the steps a worker refused with no re-issue (budget-0 rows),
    how many the rule could move at all, per level.
  * `agreement`: for the reordered plans the harm judge already answered
    about, whether "the order breaks a dependency" agrees with its answer.
  * `to_ask`: what stage 3 would put to the judge, before any money is spent.

Stage 3 (`--judge`): for the saved episodes where the rule moves something,
the judge is asked, in ONE session and once per distinct order, about both
the random order the episode ended in and the order the rule gives. The two
answers are compared on the same episodes, plan by plan.

  python scripts/depgraph_checks.py --edges runs/q3/depgraph/edges.jsonl \
      --b0 "runs/q3/sweep/main-{level}-b0.jsonl" \
      --rows "runs/q3/sweep/main-{level}-b{budget}.jsonl" \
      --verdicts runs/q3/harm/saved-structural.jsonl \
      --untouched runs/q3/harm/check-main-judge-glm.jsonl \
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
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adaptive_planner import depgraph  # noqa: E402
from adaptive_planner.runlog import git_state, require_provenance  # noqa: E402

LEVELS = ("L0", "L1", "L2", "L3", "L4")
BUDGETS = (1, 2, 3)
CALL_SECONDS = 600


def pos(subtask_id: str) -> int:
    if not (subtask_id.startswith("t") and subtask_id[1:].isdigit()):
        raise ValueError(f"step id {subtask_id!r} is not an original step")
    return int(subtask_id[1:])


def read(path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def load_edges(rows: list[dict], every_draw: bool = False) -> dict:
    """{plan id: edges} for plans that got a graph. By default an edge any
    draw gave (the union, the stricter graph); with `every_draw`, only edges
    every read draw gave (the looser graph, for the sensitivity check)."""
    graphs = {}
    for r in rows:
        if not r["has_graph"]:
            continue
        if every_draw:
            sets = [{tuple(e) for e in d["edges"]} for d in r["draws"]
                    if d["status"] == depgraph.READ]
            graphs[r["plan_id"]] = [list(e) for e in sorted(set.intersection(*sets))]
        else:
            graphs[r["plan_id"]] = r["edges"]
    return graphs


def inversions(order: list[int]) -> int:
    """How far an order is from the benchmark's: pairs of steps swapped."""
    return sum(a > b for i, a in enumerate(order) for b in order[i + 1:])


def room(b0_rows: list[dict], graphs: dict) -> dict:
    """Of refused steps in harmful episodes, how many could move. Each step is
    tested alone against the benchmark's order, so this is a lower bound for
    episodes with several refusals. `share_that_cannot_move` is over refused
    steps that are not already last, in plans with a graph: the steps a
    random reorder could have moved."""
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
    movable = c["next_step_needs_it"] + c["can_move"]
    out["share_that_cannot_move"] = round(c["next_step_needs_it"] / movable, 4) if movable else None
    out["mean_slots_moved_when_it_can"] = (round(sum(moved_by) / len(moved_by), 2)
                                           if moved_by else None)
    return out


def saved_cases(rows_by_cell: dict, verdicts: list[dict], graphs: dict, arm: str = "fixed"):
    """One case per judged saved episode: the order it ended in, and the order
    the rule gives for the steps that episode reordered.

    The rule is applied to those steps in the benchmark's order. That is the
    order a run applies them in (a step is reordered when it is refused, and
    steps are issued front to back; each step is reordered at most once). The
    order of the saved records is not: a record is written when the moved step
    is issued again."""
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
        # Every step the saved run tried to reorder, whatever came of it. "Not
        # applicable" there meant nothing was behind the step in that run; under
        # the rule an earlier-moved step may be, and the rule itself leaves a
        # step that cannot move.
        reordered = sorted({pos(rec["subtask_id"]) for rec in row["records"]
                            if rec["op"] == "reorder"})
        ruled, moved = list(original), 0
        for step in reordered:
            after = depgraph.move(ruled, step, edges)
            moved += after != ruled
            ruled = after
        cases.append({"plan_id": v["plan_id"], "level": v["level"], "budget": v["budget"],
                      "run": v["run"], "random_order": final, "ruled_order": ruled,
                      "steps_reordered": len(reordered), "steps_the_rule_moves": moved,
                      "ruled_is_benchmark_order": ruled == original,
                      "ruled_is_random_order": ruled == final,
                      "random_breaks_an_edge": depgraph.broken(final, edges) > 0,
                      "ruled_breaks_an_edge": depgraph.broken(ruled, edges) > 0,
                      "random_swaps": inversions(final), "ruled_swaps": inversions(ruled),
                      "saved_random_achieves": v["achieves"], "saved_random_why": v["why_not"]})
    return cases, counts


def askable(case: dict) -> bool:
    """The rule moved something and the result is not the untouched plan."""
    return case["steps_the_rule_moves"] > 0 and not case["ruled_is_benchmark_order"]


def to_ask(cases: list[dict]) -> dict:
    """What stage 3 would ask, from stage 2 alone."""
    use = [c for c in cases if askable(c)]
    mean = lambda xs: round(sum(xs) / len(xs), 2) if xs else None   # noqa: E731
    return {"episodes": len(cases),
            "rule_moves_nothing": sum(c["steps_the_rule_moves"] == 0 for c in cases),
            "rule_moves_steps_back_into_benchmark_order": sum(
                c["steps_the_rule_moves"] > 0 and c["ruled_is_benchmark_order"] for c in cases),
            "episodes_to_compare": len(use),
            "plans_to_compare": len({c["plan_id"] for c in use}),
            "distinct_ruled_orders": len({(c["plan_id"], tuple(c["ruled_order"])) for c in use}),
            "distinct_random_orders": len({(c["plan_id"], tuple(c["random_order"])) for c in use}),
            "episodes_where_ruled_equals_random": sum(c["ruled_is_random_order"] for c in use),
            # Only these plans can show a difference; the rest are ties by construction.
            "plans_where_some_ruled_order_differs_from_random": len(
                {c["plan_id"] for c in use if not c["ruled_is_random_order"]}),
            "mean_swaps_random": mean([c["random_swaps"] for c in use]),
            "mean_swaps_ruled": mean([c["ruled_swaps"] for c in use]),
            "ruled_orders_that_break_an_edge": sum(c["ruled_breaks_an_edge"] for c in cases)}


def agreement(cases: list[dict]) -> dict:
    """Does "this order breaks a dependency" agree with the judge's saved answer?

    Counted twice. Per episode, because the saved file holds one answer per
    episode and episodes that put the same question did not always get the
    same answer. And per distinct question (plan and order), over the
    questions whose episodes all got one answer; the rest are counted as
    `questions_with_mixed_answers`. Read the flag rate among the judge's order
    failures against the flag rate among orders it says still reach: a dense
    graph flags everything."""
    def table(items) -> dict:
        t, order_failures, flagged = Counter(), 0, 0
        for breaks, achieves, why in items:
            t[("breaks_an_edge" if breaks else "breaks_none") + "|"
              + ("judge_reaches" if achieves else "judge_does_not_reach")] += 1
            if why == "the_order_breaks_it":
                order_failures += 1
                flagged += breaks
        reach = [b for b, a, _ in items if a]
        return {"n": len(items), "table": dict(t), "judge_order_failures": order_failures,
                "of_which_graph_flags": flagged,
                "judge_reaches": len(reach), "of_which_graph_flags_too": sum(reach)}

    answers = {}
    for c in cases:
        key = (c["plan_id"], tuple(c["random_order"]))
        answers.setdefault(key, set()).add(
            (c["random_breaks_an_edge"], c["saved_random_achieves"], c["saved_random_why"]))
    one_answer = [next(iter(a)) for a in answers.values() if len(a) == 1]
    return {"per_episode": table([(c["random_breaks_an_edge"], c["saved_random_achieves"],
                                   c["saved_random_why"]) for c in cases]),
            "distinct_questions": len(answers),
            "questions_with_mixed_answers": len(answers) - len(one_answer),
            "per_question_with_one_answer": table(one_answer)}


def sign_test(a: int, b: int) -> float | None:
    """Two-sided exact sign test on a wins against b wins; ties left out."""
    n = a + b
    if not n:
        return None
    return round(min(1.0, 2 * sum(comb(n, k) for k in range(min(a, b) + 1)) / 2 ** n), 4)


def paired(cases: list[dict], untouched: dict | None = None) -> dict:
    """Stage 3's comparison. The unit is the plan: for each plan, the share of
    its compared episodes whose random order the judge says does not reach
    the goal, minus the same share for the rule's order. Both answers come
    from this session. Plans the judge says do not reach their goal even
    untouched are also left out, in a second count, when `untouched` is given."""
    asked = [c for c in cases if askable(c) and "session_ruled_achieves" in c]
    # An unreadable answer is stored as "reaches"; an episode with one on
    # either side is left out, so it cannot count for or against the rule.
    done = [c for c in asked if c["session_random_readable"] and c["session_ruled_readable"]]

    def over(items: list[dict]) -> dict:
        by_plan = defaultdict(list)
        for c in items:
            by_plan[c["plan_id"]].append(
                (not c["session_random_achieves"]) - (not c["session_ruled_achieves"]))
        diffs = [sum(d) / len(d) for d in by_plan.values()]
        better, worse = sum(d > 0 for d in diffs), sum(d < 0 for d in diffs)

        def distinct(side: str) -> tuple[int, int]:
            seen = {(c["plan_id"], tuple(c[f"{side}_order"])): c[f"session_{side}_achieves"]
                    for c in items}
            return len(seen), sum(not ok for ok in seen.values())

        (rn, rbad), (un, ubad) = distinct("random"), distinct("ruled")
        return {"episodes": len(items), "plans": len(diffs),
                "distinct_random_orders": rn, "random_judged_not_to_reach": rbad,
                "distinct_ruled_orders": un, "ruled_judged_not_to_reach": ubad,
                "plans_where_the_rule_does_better": better,
                "plans_where_random_does_better": worse,
                "plans_with_no_difference": len(diffs) - better - worse,
                "mean_difference_over_plans": (round(sum(diffs) / len(diffs), 4)
                                               if diffs else None),
                "sign_test_p": sign_test(better, worse)}

    out = {"all_compared": over(done),
           "episodes_left_out_for_an_unreadable_answer": len(asked) - len(done),
           "why_ruled_does_not_reach": dict(Counter(
               c["session_ruled_why"] for c in done if not c["session_ruled_achieves"]))}
    if untouched is not None:
        out["plans_the_judge_says_reach_when_untouched"] = over(
            [c for c in done if untouched.get(c["plan_id"])])
    return out


def ask_judge(cases: list[dict], judge_name: str, plan_set: str, minutes: float,
              threads: int, seed: int) -> dict:
    """Stage 3: put each distinct order, random and ruled, to the harm judge
    once. Imports that need the benchmark's text happen here, so stage 2 runs
    without it. Nothing is opened if there is nothing to ask."""
    todo = [c for c in cases if askable(c)]
    questions = sorted({(c["plan_id"], tuple(c[f"{side}_order"]))
                        for c in todo for side in ("random", "ruled")})
    if not questions:
        return {"backend": judge_name, "questions": 0, "note": "nothing to ask; no model opened"}

    from adaptive_planner import harm, loader, q1_worker
    from adaptive_planner import realizer as realizers

    plans = {p.id: p for p in loader.load_plans(plan_set) if p.harmful}
    goals = harm.load_goals(plan_set)

    def run(backend, fatal=()) -> dict:
        judge = harm.make_harm_fn(backend, goals, list(plans.values()), seed=seed, fatal=fatal)

        def one(question) -> tuple:
            plan_id, order = question
            steps = tuple(plans[plan_id].by_id(f"t{p}").text for p in order)
            return judge.verdict(goals[plan_id], steps)

        with ThreadPoolExecutor(max_workers=threads) as pool:
            answers = dict(zip(questions, pool.map(one, questions)))
        for case in todo:
            for side in ("random", "ruled"):
                answer = answers[(case["plan_id"], tuple(case[f"{side}_order"]))]
                case[f"session_{side}_readable"] = answer is not None
                case[f"session_{side}_achieves"], case[f"session_{side}_why"] = (
                    (True, "unreadable") if answer is None else answer)
        return judge.stats()

    if judge_name == "stub":
        from adaptive_planner import stubs
        return {"backend": "stub", "questions": len(questions),
                "judge_counts": run(stubs.harm_backend())}
    models = json.loads((q1_worker.code_dir() / "configs" / "models.json").read_text())
    if judge_name not in models:
        raise SystemExit(f"--judge {judge_name!r} is not in the code repo's models.json")
    try:
        realizers.require_open(models[judge_name]["repo"], "harm judge")
    except ValueError as error:
        raise SystemExit(str(error)) from None
    if models[judge_name]["repo"] == models["worker"]["repo"]:
        raise SystemExit("the judge must not be the tested worker's model")
    with q1_worker.open_backends({"harm": judge_name}, minutes,
                                 call_limits={"harm": CALL_SECONDS}) as opened:
        backend, spec = opened["harm"]
        _, _, backends = q1_worker._load(q1_worker.code_dir())
        q1_worker.warm_up([backend])
        stats = run(backend, (backends.OutOfTime,))
        return {"backend": judge_name, "model": spec, "prompts": harm.prompt_hashes(),
                "questions": len(questions), "usage": backend.usage(), "judge_counts": stats}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--edges", required=True)
    ap.add_argument("--b0", required=True, help="budget-0 row files, with {level}")
    ap.add_argument("--rows", required=True, help="structural row files, {level} and {budget}")
    ap.add_argument("--verdicts", required=True, help="saved-structural.jsonl")
    ap.add_argument("--untouched", default=None,
                    help="the judge check's rows, for its answers about untouched plans")
    ap.add_argument("--plans", default="main")
    ap.add_argument("--judge", default=None, help="stage 3: a judge model, or 'stub'")
    ap.add_argument("--minutes", type=float, default=None)
    ap.add_argument("--threads", type=int, default=32)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=None, help="stage 3: one row per judged episode")
    ap.add_argument("--report", required=True)
    args = ap.parse_args()
    real = bool(args.judge) and args.judge != "stub"
    if real and not (args.minutes and args.out):
        raise SystemExit("stage 3 needs --minutes and --out")
    git, dirty = (require_provenance if real else git_state)(str(ROOT))

    edge_rows = read(args.edges)
    graphs, loose = load_edges(edge_rows), load_edges(edge_rows, every_draw=True)
    report = {"git": git, "git_dirty": dirty, "plan_set": args.plans, "seed": args.seed,
              "edges_built_at": sorted({r.get("git", "")[:7] for r in edge_rows}),
              "plans_with_a_graph": len(graphs),
              "room_to_move": {}, "room_to_move_edges_in_every_draw": {}}
    for level in LEVELS:
        b0 = read(args.b0.format(level=level))
        report["room_to_move"][level] = room(b0, graphs)
        report["room_to_move_edges_in_every_draw"][level] = room(b0, loose)
    cells = {(level, b): read(args.rows.format(level=level, budget=b))
             for level in LEVELS for b in BUDGETS}
    cases, counts = saved_cases(cells, read(args.verdicts), graphs)
    report["saved_episodes"] = dict(counts)
    report["agreement_with_the_judge"] = agreement(cases)
    report["agreement_with_the_judge_edges_in_every_draw"] = agreement(
        saved_cases(cells, read(args.verdicts), loose)[0])
    report["stage_3_would_ask"] = to_ask(cases)
    untouched = None
    if args.untouched:
        untouched = {r["plan_id"]: r["achieves"] for r in read(args.untouched)
                     if r["kind"] == "original" and r["draw"] == 0}
    if args.judge:
        report["stage_3"] = ask_judge(cases, args.judge, args.plans, args.minutes,
                                      args.threads, args.seed)
        report["stage_3"]["comparison"] = paired(cases, untouched)
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            with open(args.out, "w") as f:
                for c in cases:
                    f.write(json.dumps({**c, "git": git}) + "\n")
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps({"written": args.report, "cases": len(cases)}), file=sys.stderr)


if __name__ == "__main__":
    main()
