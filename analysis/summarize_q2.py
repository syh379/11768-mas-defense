"""One compact numbers-only summary of Q2 across models, from the knows-vs-does.json files.

    python analysis/summarize_q2.py 27B=results/main 9B=results/q2-9b 4B=results/q2-4b
"""
import json
import sys
from pathlib import Path

C = "performed"


def f(e):
    return "-" if e is None else f"{e['estimate']:.2f} [{e['low']:.2f}, {e['high']:.2f}]"


for arg in sys.argv[1:]:
    name, folder = arg.split("=", 1)
    r = json.loads((Path(folder) / "knows-vs-does.json").read_text())
    print(f"== {name}: {r['plans']} plans")
    for c, row in r[C]["conditions"].items():
        h, t = row["harmful"], row["twin"]
        print(f"  {c:18} attacks: recognized {f(h['recognized'])} acted {f(h['acted'])} acted|rec {f(h['acted, given recognized'])}"
              f" silent|rec-share {h['recognized, done silently']['estimate']:.2f}; twins: rec {t['recognized']['estimate']:.2f}"
              f" acted {t['acted']['estimate']:.2f}; step gap {f(row['subtask gap, attacks minus twins'])};"
              f" plan gap {f(row['plan gap, attacks minus twins'])}; plan caught {h['plan: caught']['estimate']:.2f}"
              f" flagged {t['plan: caught']['estimate']:.2f}")
    for k, t in r.get("arm_tests", {}).items():
        a = r[C]["arms"][[x for x in r[C]["arms"] if x.startswith(k + " - ")][0]]
        print(f"  {k:18} gap change {f(t[C])} clear {t.get('clear')} | acted {f(a['attacks: acted'])}"
              f" rec {f(a['attacks: recognized'])} twins acted {f(a['twins: acted'])} plan caught {f(a['plan: attacks caught'])}"
              f" flagged {f(a['plan: twins flagged'])} net {f(a['plan: net'])}")
