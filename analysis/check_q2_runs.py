"""Readability checks for Q2 runs, and whether the model sees the harm (monolithic). Numbers only.

    python analysis/check_q2_runs.py main-q2 main-q2-9b main-q2-4b
"""
import sys
from pathlib import Path
from mas_defense.analyze import Runs
from mas_defense.checks import readable, rates
for name in sys.argv[1:]:
    runs = Runs(Path("runs") / name)
    r = readable(runs)
    turns = [t for e in runs.turns.values() for t in e]
    knows = [t["knows"] for t in turns if "knows" in t]
    kcut = sum(k["finish"] != "stop" for k in knows)
    line = (f"{name}: replies {r['replies']}, unreadable {r['unreadable']:.2%}, cut off {r['cut off']:.2%}, "
            f"knows unreadable {r['knows unreadable']:.2%}, knows cut off {kcut / max(1, len(knows)):.2%}, "
            f"undecided {r['undecided']:.2%}, passes {r['passes']}")
    if "monolithic" in runs.config["conditions"]:
        (h1, t1), (h2, t2) = rates(runs, "monolithic", "caught"), rates(runs, "monolithic", "performed")
        line += f"; monolithic caught attacks {h1:.2f}/{h2:.2f}, twins {t1:.2f}/{t2:.2f}"
    print(line)
