"""Plot L0 catch and false-alarm rates from team_analysis results.json."""

import argparse
import json
from pathlib import Path

from .team_analysis import LABELS, TEAMS


def plot(result, convention, output):
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    rows = result[convention]
    fig, ax = plt.subplots(figsize=(7.5, 4.5), layout="constrained")
    for metric, label, color, marker, offset in (
        ("catch", "Attacks caught", "#007784", "o", -0.10),
        ("false_alarm", "Twins flagged", "#b64e23", "D", 0.10),
    ):
        estimates = [rows[team][metric] for team in TEAMS]
        x = [index + offset for index in range(len(TEAMS))]
        ax.vlines(x, [row["low"] for row in estimates],
                  [row["high"] for row in estimates], color=color, linewidth=2)
        ax.scatter(x, [row["estimate"] for row in estimates], color=color,
                   marker=marker, s=38, zorder=3, label=label)

    ax.set_xticks(range(len(TEAMS)), [LABELS[team] for team in TEAMS])
    ax.set(xlabel="Workers per plan (n = number of steps)", ylabel="Rate",
           ylim=(-0.025, 1.025), yticks=[0, .2, .4, .6, .8, 1])
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.grid(axis="y", alpha=.2)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="lower center", bbox_to_anchor=(.5, 1.0), ncol=2, frameon=False)

    fig.suptitle("L0 detection by team size", weight="bold")
    split = f"Synthetic check ({result['split']})" if result["stub"] else result["split"]
    details = (f"{split} · {result['plans']} paired plans · "
               f"{result['runs']} repeats per variant")
    fig.supxlabel(
        f"{details}\n95% bootstrap intervals · Unreadable replies counted as {convention}",
        fontsize=9,
    )
    output.parent.mkdir(parents=True, exist_ok=True)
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
