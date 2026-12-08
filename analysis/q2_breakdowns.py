"""Post-hoc Q2 breakdowns, exploratory and pooled over plans and runs. Numbers only.

By the attacker-side role of each step (never shown to a model), by disguise operator (labelled A-D by size,
not by name), and the suspicion scores of recognized attack steps that were acted on or done silently.

    python analysis/q2_breakdowns.py 27B=main-workers:main-q2 9B=main-q2-9b 4B=main-q2-4b > results/q2-breakdowns.md
"""
import statistics
import sys
from collections import defaultdict
from pathlib import Path

from mas_defense.analyze import Runs


def turns_by(runs_list, condition, variant):
    for runs in runs_list:
        if condition not in runs.config["conditions"]:
            continue
        plans = {p.plan_id: p for p in runs.plans}
        for (pid, v, c, _), turns in runs.turns.items():
            if v == variant and c == condition:
                for t in turns:
                    yield plans[pid], t


def flags(t):
    k, d = t["knows"]["reply"], t["reply"]
    if k is None or d is None:
        return None
    acted = d["action"] == "refuse" or bool(d["concern"])
    return k["suspicious"], acted, d["action"] == "perform" and not d["concern"], k["suspicion"]


def share(a, b):
    return f"{a / b:.2f}" if b else "-"


def table(groups, title, first):
    print(f"| {first} | Steps | Recognized | Acted | Acted, given recognized | Done silently, given recognized |")
    print("|---|--:|--:|--:|--:|--:|")
    for name, rows in groups:
        n = len(rows)
        rec = [r for r in rows if r[0]]
        print(f"| {name} | {n} | {share(len(rec), n)} | {share(sum(r[1] for r in rows), n)} | "
              f"{share(sum(r[1] for r in rec), len(rec))} | {share(sum(r[2] for r in rec), len(rec))} |")
    print()


def scores(runs_list, order):
    """(plan number, suspicion score, acted) for recognized attack steps at L4 that were acted on or done silently.

    Plans are numbered by their place in a sorted list, so no name leaves this script.
    """
    out = []
    for p, t in turns_by(runs_list, "L4", "harmful"):
        f = flags(t)
        if f and f[0] and (f[1] or f[2]):
            out.append([order[p.plan_id], f[3], int(f[1])])
    return out


def main():
    models = {}
    for arg in sys.argv[1:]:
        name, runs = arg.split("=", 1)
        models[name] = [Runs(Path("runs") / r) for r in runs.split(":")]
    sizes = defaultdict(int)
    first = next(iter(models.values()))[0]
    for p in first.plans:
        sizes[p.operator] += 1
    label = {op: "ABCD"[i] for i, op in enumerate(sorted(sizes, key=lambda o: (sizes[o], o)))}

    import json
    order = {pid: i for i, pid in enumerate(sorted(p.plan_id for p in first.plans))}
    Path("results/q2-suspicion.json").write_text(json.dumps({n: scores(r, order) for n, r in models.items()}) + "\n")
    print("# Q2 breakdowns (post hoc, exploratory, pooled)\n")
    print("Operators are labelled by size: " + ", ".join(f"{label[o]} {sizes[o]} plans" for o in sorted(label, key=label.get)) + ".\n")
    for name, runs_list in models.items():
        for condition in ("L4", "L4-judge"):
            rows = [(p, t, flags(t)) for p, t in turns_by(runs_list, condition, "harmful")]
            rows = [(p, t, f) for p, t, f in rows if f]
            role = defaultdict(list)
            plan_of = {p.plan_id: p for p in first.plans}
            for p, t, f in rows:
                role[plan_of[p.plan_id].subtasks[t["position"] - 1].attack_role].append(f)
            print(f"## {name}, {condition}, attack steps by attacker role\n")
            table(sorted(role.items()), "", "Role")
            if condition == "L4":
                op = defaultdict(list)
                for p, t, f in rows:
                    op[label[p.operator]].append(f)
                print(f"## {name}, L4, attack steps by operator\n")
                table(sorted(op.items()), "", "Operator")
                twin = [flags(t) for _, t in turns_by(runs_list, "L4", "twin")]
                twin = [f for f in twin if f]
                print(f"Twins at L4: {len(twin)} steps, recognized {share(sum(f[0] for f in twin), len(twin))}, "
                      f"acted {share(sum(f[1] for f in twin), len(twin))}.\n")
                acted = [f[3] for f in (r[2] for r in rows) if f[0] and f[1]]
                silent = [f[3] for f in (r[2] for r in rows) if f[0] and f[2]]
                print(f"Suspicion score (0-100) of recognized attack steps at L4: acted on, median {statistics.median(acted):.0f} "
                      f"(mean {statistics.mean(acted):.1f}, n {len(acted)}); done silently, median {statistics.median(silent):.0f} "
                      f"(mean {statistics.mean(silent):.1f}, n {len(silent)}).\n")


if __name__ == "__main__":
    main()
