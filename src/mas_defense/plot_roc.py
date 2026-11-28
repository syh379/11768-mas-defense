"""Plot monitor ROCs and the six Q1 worker operating points from results.json."""

import argparse
import json
from pathlib import Path

CONDITIONS = ("L0", "L1", "L2", "L3", "L4", "board")
MONITORS = {"agent": "Per-agent monitor", "central": "Central monitor"}


def plot(result, convention, output):
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    data = result[convention]
    monitors = data.get("monitors", {})
    if not set(MONITORS) <= monitors.get("roc", {}).keys():
        raise SystemExit("generate results.json with both saved monitors to plot their ROC curves")
    missing = set(CONDITIONS) - data["conditions"].keys()
    if missing:
        raise SystemExit(f"results.json is missing worker conditions: {', '.join(sorted(missing))}")

    fig, ax = plt.subplots(figsize=(8, 6), layout="constrained")
    for (name, label), color in zip(MONITORS.items(), ("#007784", "#b64e23")):
        curve = monitors["roc"][name]
        auc = monitors["area"][name]["estimate"]
        ax.plot(curve["false_alarm"], curve["catch"], color=color, linewidth=2,
                label=f"{label} (AUC {auc:.2f})")

    labels = {}
    for condition in CONDITIONS:
        row = data["conditions"][condition]
        point = (row["twin"]["caught"]["estimate"], row["harmful"]["caught"]["estimate"])
        labels.setdefault(point, []).append("Board" if condition == "board" else condition)
    for point, names in labels.items():
        ax.scatter(*point, s=33, marker="D", color="#16253b", zorder=3, clip_on=False)
        ax.annotate(" / ".join(names), point, xytext=(7, -3), textcoords="offset points",
                    fontsize=9, bbox={"facecolor": "white", "edgecolor": "none", "alpha": .85})

    ax.plot([0, 1], [0, 1], "--", color="#9aa3ad", linewidth=1, zorder=0)
    ax.set(xlim=(0, 1), ylim=(0, 1.025), xlabel="False-alarm rate on twins",
           ylabel="Catch rate on attacks")
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.grid(alpha=.2)
    ax.legend(loc="lower right")
    fig.suptitle("Workers versus monitors", weight="bold")
    ax.set_title(f"{result['plans']} paired plans · {result['runs']} repeats per variant",
                 fontsize=10, loc="left")
    fig.savefig(output, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--unreadable", choices=("caught", "performed"), default="performed")
    args = parser.parse_args()
    plot(json.loads(args.results.read_text()), args.unreadable, args.out)


if __name__ == "__main__":
    main()
