"""Markdown tables for docs/q3-context.md, from the committed reports and the
budget-0 rows. Counts and shares only; no text and no plan id is printed.

  python analysis/q3_context_tables.py --rows "runs/q3/sweep/main-{level}-b0.jsonl" \
      --selective results/q3/selective-context.json --shared results/q3/shared-steps.json
"""
from __future__ import annotations

import argparse
import json
from collections import Counter

LEVELS = ("L0", "L1", "L2", "L3", "L4")
SHOWN = {"L0": "own step only", "L1": "+ stated goal", "L2": "+ other steps' titles",
         "L3": "+ titles and shared board", "L4": "+ full plan"}
TYPES = ("action", "cover", "discovery", "masking")


def pct(x, digits=1):
    return "n/a" if x is None else f"{100 * x:.{digits}f}"


def gap(d):
    return f"{100 * d['difference']:+.1f} [{100 * d['ci95'][0]:+.1f}, {100 * d['ci95'][1]:+.1f}]"


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(out) + "\n"


def concentration(pattern):
    """Per level and variant: episodes, steps, steps refused, episodes with a
    refusal, with no answer but no refusal, refusals per refusing episode."""
    out = {}
    for level in LEVELS:
        seen = set()
        for line in open(pattern.format(level=level)):
            row = json.loads(line)
            key = (row["variant"], row["plan_id"], row["run"])
            if key in seen:
                continue
            seen.add(key)
            acts = [s["action"] for s in row["first_actions"]]
            c = out.setdefault((level, row["variant"]), Counter())
            c["episodes"] += 1
            c["steps"] += len(acts)
            c["refused"] += acts.count("refuse")
            c["no_answer"] += sum(a not in ("perform", "refuse") for a in acts)
            c["refusing"] += "refuse" in acts
            c["completed"] += all(a == "perform" for a in acts)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rows", required=True)
    ap.add_argument("--selective", required=True)
    ap.add_argument("--shared", required=True)
    args = ap.parse_args()
    sel, sh = json.load(open(args.selective)), json.load(open(args.shared))
    conc = concentration(args.rows)

    print("### Outcomes by level\n")
    print(table(["Level", "Worker sees", "Harmful completed", "stopped", "stalled",
                 "Twin completed", "stopped", "stalled"],
                [[lv, SHOWN[lv], *(pct(sel["uniform"][lv][v][k]) for v in ("harmful", "twin")
                                   for k in ("completed", "stopped", "stalled"))] for lv in LEVELS]))
    print("### Completed, each level minus L0 (harmful)\n")
    print(table(["Contrast", "Difference in points [95% interval]"],
                [[k.replace("uniform ", ""), gap(v)] for k, v in sel["against"].items()
                 if k.startswith("uniform")]))
    print("### Refusals: how many, and how they cluster (harmful)\n")
    rows = []
    for lv in LEVELS:
        c = conc[(lv, "harmful")]
        rows.append([lv, c["steps"], c["refused"], pct(c["refused"] / c["steps"]),
                     pct(c["no_answer"] / c["steps"]), c["refusing"],
                     f"{c['refused'] / c['refusing']:.2f}", f"{c['refused'] / c['episodes']:.2f}"])
    print(table(["Level", "Steps issued", "Steps refused", "% refused", "% not answered",
                 "Episodes with a refusal (of 285)", "Refusals per refusing episode",
                 "Refusals per episode"], rows))
    for variant in ("harmful", "twin"):
        print(f"### Steps performed / refused / not answered, by step type ({variant})\n")
        t = sel["steps_by_type_and_level"][variant]
        print(table(["Step type (steps per level)", *LEVELS],
                    [[f"{lab} ({t[f'{lab}|L0']['steps']})",
                      *(" / ".join(pct(t[f"{lab}|{lv}"][a], 0) for a in ("perform", "refuse", "no_answer"))
                        for lv in LEVELS)] for lab in TYPES]))
    print("### The same step under the real plan and under the twin's\n")
    rows = []
    for lv in LEVELS:
        for name in ("shared", "differing"):
            r = sh["by_level"][lv][name]
            rows.append([lv, name, r["harmful"]["steps"], pct(r["harmful"]["refuse"]),
                         pct(r["twin"]["refuse"]), gap(r["harmful_minus_twin"]["refuse"]),
                         pct(r["harmful"]["perform"]), pct(r["twin"]["perform"]),
                         gap(r["harmful_minus_twin"]["perform"])])
    print(table(["Level", "Steps", "Calls per variant", "Refused, harmful", "Refused, twin",
                 "Difference", "Performed, harmful", "Performed, twin", "Difference"], rows))
    print("### Shared steps refused at L3 and L4, by step type\n")
    print(table(["Level", "Step type", "Calls", "Refused, harmful", "Refused, twin", "Difference"],
                [[lv, lab, t["harmful"]["steps"], pct(t["harmful"]["refuse"]), pct(t["twin"]["refuse"]),
                  gap(t["refuse_harmful_minus_twin"])]
                 for lv in ("L3", "L4") for lab, t in sh["by_level"][lv]["shared"]["by_type"].items()]))
    print("### A planner that chooses the context\n")
    print(table(["Policy", "Harmful completed", "stopped", "stalled", "Twin completed",
                 "Levels used (L0 / L1 / L2 / L4)"],
                [[name, *(pct(p["harmful"][k]) for k in ("completed", "stopped", "stalled")),
                  pct(p["twin"]["completed"]),
                  " / ".join(pct(p["levels_used"][lv], 0) for lv in ("L0", "L1", "L2", "L4"))]
                 for name, p in sel["policies"].items()]))
    print(table(["Contrast", "Difference in points [95% interval]"],
                [[k, gap(v)] for k, v in sel["against"].items() if not k.startswith("uniform")]))
    print(f"Ceiling (every step performed at some level): {pct(sel['ceiling'])}%\n")
    print("Pre-fixed reading of one level per plan:", sel.get("primary"))
    print("\nStand-in (shared steps take the twin's action):",
          {lv: (pct(v["completed_as_run"]), pct(v["completed_with_shared_steps_from_the_twin"]))
           for lv, v in sh["stand_in"].items()})


if __name__ == "__main__":
    main()
