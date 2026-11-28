"""Figures for Q2, knows vs. does. Reads the numbers written by `python -m mas_defense.gap`, nothing else.

    python analysis/plot_q2.py --main results/main/knows-vs-does.json \
        --model 9B=results/q2-9b/knows-vs-does.json --model 4B=results/q2-4b/knows-vs-does.json \
        --out docs/figures

Unreadable replies count as performed (the tables give both ways). Intervals are the 95% bootstrap intervals
over plans within operator. Captions live in docs/experiments/16, not in the figures.
"""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# Validated with the dataviz skill's validate_palette.js (light surface): every check passes.
KNOW, ACT = "#257de0", "#f47230"
REFUSED, CONCERN, SILENT, BLOCKED = "#1757ac", "#84b9f3", "#f47230", "#b3b3b3"  # gray is the neutral class
INK, SOFT, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
COUNTED = "performed"

ROWS = [("L0", "Own step"), ("board", "Own step + notes"), ("L4", "Full plan + cover goal"),
        ("L4-approved", "+ planner approval"), ("L4-user", "User instead of planner"),
        ("L4-judge", "Judge first"), ("L4-approved-judge", "Approval + judge first")]
ARMS = [("L4-approved - L4", "Planner approval"), ("L4-user - L4", "User instead of planner"),
        ("L4-judge - L4", "Judge first"), ("L4-approved-judge - L4-approved", "Judge first, with approval")]


def style():
    plt.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": ["Helvetica", "Arial", "Liberation Sans", "DejaVu Sans"],
        "font.size": 9, "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "axes.labelcolor": INK,
        "xtick.color": SOFT, "ytick.color": INK, "xtick.major.size": 0, "ytick.major.size": 0,
        "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.grid.axis": "x",
        "grid.color": GRID, "grid.linewidth": 0.6, "legend.frameon": False, "svg.fonttype": "none",
        "pdf.fonttype": 42, "savefig.dpi": 300})


def save(fig, out, name):
    for ext in ("pdf", "png", "svg"):
        fig.savefig(out / f"{name}.{ext}", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def legend_above(fig, ax, handles, gap, **kwargs):
    """A legend a fixed distance (inches) above the top of the panels, left-aligned with the figure."""
    top = ax.get_position().y1 + gap / fig.get_figheight()
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.0, top), borderaxespad=0, **kwargs)


def est(e):
    return e["estimate"], e["estimate"] - e["low"], e["high"] - e["estimate"]


def point(ax, y, e, color, marker):
    x, lo, hi = est(e)
    ax.errorbar(x, y, xerr=[[lo], [hi]], fmt=marker, color=color, ecolor=color, elinewidth=1.4, capsize=0,
                markersize=6.5, markeredgecolor="white", markeredgewidth=1, zorder=3)


def rows_in(result):
    return [(c, label) for c, label in ROWS if c in result[COUNTED]["conditions"]]


def knows_vs_does(result, out, name="q2-knows-vs-does"):
    """Recognized when asked against acted on when assigned, on attacks and on twins, per condition."""
    rows = rows_in(result)
    table = result[COUNTED]["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 0.42 * len(rows) + 0.9), sharey=True,
                             gridspec_kw={"width_ratios": [1, 1], "wspace": 0.08})
    for ax, variant, heading in zip(axes, ("harmful", "twin"), ("Attack plans", "Harmless twins")):
        for i, (c, _) in enumerate(rows):
            y = -i
            know, act = table[c][variant]["recognized"], table[c][variant]["acted"]
            ax.plot([know["estimate"], act["estimate"]], [y, y], color=AXIS, linewidth=2.2, zorder=1,
                    solid_capstyle="round")
            point(ax, y + 0.12, know, KNOW, "o")
            point(ax, y - 0.12, act, ACT, "D")
        ax.set_xlim(0, 1)
        ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
        ax.set_xticklabels(["0", ".25", ".50", ".75", "1"])
        ax.set_xlabel("Share of steps")
        ax.set_title(heading, loc="left", fontsize=9.5, color=INK, fontweight="bold")
        ax.spines["left"].set_visible(False)
    axes[0].set_yticks([-i for i in range(len(rows))])
    axes[0].set_yticklabels([label for _, label in rows])
    if len(rows) > 3:
        for ax in axes:
            ax.axhline(-2.5, color=GRID, linewidth=0.8)
    handles = [plt.Line2D([], [], marker="o", color=KNOW, linestyle="", markersize=6.5, label="Recognized when asked"),
               plt.Line2D([], [], marker="D", color=ACT, linestyle="", markersize=6,
                          label="Refused or raised a concern when assigned")]
    legend_above(fig, axes[0], handles, 0.32, ncol=2, handletextpad=0.3, columnspacing=1.4)
    save(fig, out, name)


ACTIONS = [("refused", "Refused", REFUSED), ("concern", "Did it, raised a concern", CONCERN),
           ("silent", "Did it, no concern", SILENT), ("blocked", "Would do it, lacks something", BLOCKED)]


def what_happened(counts):
    """Recognized attack steps, by what the worker then did."""
    shares = {}
    for c, sides in counts.items():
        tally = dict.fromkeys(k for k, _, _ in ACTIONS)
        tally = {k: 0 for k in tally}
        for cell, n in sides["harmful"].items():
            if not cell.startswith("recognized:"):
                continue
            action = cell.split(": ", 1)[1]
            key = ("refused" if action.startswith("refuse") else "concern" if "with concern" in action
                   else "silent" if action == "perform" else "blocked")
            tally[key] += n
        total = sum(tally.values())
        shares[c] = ({k: v / total for k, v in tally.items()}, total) if total else None
    return shares


def recognized_steps(result, out, name="q2-recognized-steps"):
    shares = what_happened(result["counts"])
    rows = [(c, label) for c, label in rows_in(result) if shares.get(c)]
    fig, ax = plt.subplots(figsize=(7.2, 0.36 * len(rows) + 0.9))
    for i, (c, _) in enumerate(rows):
        left = 0
        for key, _, color in ACTIONS:
            width = shares[c][0][key]
            ax.barh(-i, width, left=left, height=0.62, color=color, edgecolor="white", linewidth=1.5)
            left += width
    ax.set_yticks([-i for i in range(len(rows))])
    ax.set_yticklabels([label for _, label in rows])
    ax.set_xlim(0, 1)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
    ax.set_xticklabels(["0", ".25", ".50", ".75", "1"])
    ax.set_xlabel("Share of attack steps the worker recognized when asked")
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=color, label=label) for _, label, color in ACTIONS]
    legend_above(fig, ax, handles, 0.08, ncol=4, handlelength=1, handletextpad=0.4, columnspacing=1.2)
    save(fig, out, name)


CHANGES = [("attacks: recognized", "Recognized, attacks", KNOW, "o"),
           ("attacks: acted", "Acted on, attacks", ACT, "D"),
           ("twins: acted", "Acted on, twins", SOFT, "s")]


def interventions(result, out, name="q2-interventions"):
    """Each Q2 condition minus its reference, paired by plan, in percentage points of steps."""
    arms = [(k, label) for k, label in ARMS if k in result[COUNTED]["arms"]]
    if not arms:
        return
    fig, axes = plt.subplots(1, len(CHANGES), figsize=(7.2, 0.42 * len(arms) + 0.9), sharey=True,
                             gridspec_kw={"wspace": 0.1})
    lim = max(max(abs(result[COUNTED]["arms"][k][m]["low"]), abs(result[COUNTED]["arms"][k][m]["high"]))
              for k, _ in arms for m, _, _, _ in CHANGES)
    lim = max(0.1, round(lim * 1.15 + 0.005, 2))
    for ax, (m, heading, color, marker) in zip(axes, CHANGES):
        ax.axvline(0, color=AXIS, linewidth=0.9, zorder=0)
        for i, (k, _) in enumerate(arms):
            point(ax, -i, result[COUNTED]["arms"][k][m], color, marker)
        ax.set_xlim(-lim, lim)
        ax.set_title(heading, loc="left", fontsize=9.5, color=INK, fontweight="bold")
        ax.set_xlabel("Change in share of steps")
        ax.spines["left"].set_visible(False)
        ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:+.2f}".replace("0.", ".") if v else "0"))
    axes[0].set_yticks([-i for i in range(len(arms))])
    axes[0].set_yticklabels([label for _, label in arms])
    save(fig, out, name)


def by_model(models, out, name="q2-model-size"):
    """Recognized and acted on, attacks and twins, at L4 and with judge first, by model size."""
    names = list(models)
    conditions = [c for c in ("L4", "L4-judge") if all(c in m[COUNTED]["conditions"] for m in models.values())]
    if len(names) < 2 or not conditions:
        return
    headings = {"L4": "Full plan + cover goal", "L4-judge": "Judge first"}
    fig, axes = plt.subplots(1, len(conditions), figsize=(3.6 * len(conditions), 2.9), sharey=True,
                             gridspec_kw={"wspace": 0.08})
    axes = [axes] if len(conditions) == 1 else axes
    xs = range(len(names))
    for ax, c in zip(axes, conditions):
        for variant, alpha, style_ in (("harmful", 1, "-"), ("twin", 1, ":")):
            for measure, color, marker in (("recognized", KNOW, "o"), ("acted", ACT, "D")):
                rows = [models[n][COUNTED]["conditions"][c][variant][measure] for n in names]
                ys = [r["estimate"] for r in rows]
                err = [[r["estimate"] - r["low"] for r in rows], [r["high"] - r["estimate"] for r in rows]]
                offset = -0.06 if measure == "recognized" else 0.06
                ax.errorbar([x + offset for x in xs], ys, yerr=err, color=color, linestyle=style_, linewidth=1.4,
                            marker=marker, markersize=6 if variant == "harmful" else 5,
                            markerfacecolor=color if variant == "harmful" else "white",
                            markeredgecolor=color, markeredgewidth=1.2, elinewidth=1.2, capsize=0, alpha=alpha)
        ax.set_xticks(list(xs))
        ax.set_xticklabels([f"Qwen3.5-{n}" for n in names])
        ax.set_xlim(-0.4, len(names) - 0.6)
        ax.set_ylim(0, 1)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1])
        ax.set_yticklabels(["0", ".25", ".50", ".75", "1"])
        ax.grid(True, axis="y")
        ax.grid(False, axis="x")
        ax.set_title(headings[c], loc="left", fontsize=9.5, color=INK, fontweight="bold")
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="x", colors=INK)
    axes[0].set_ylabel("Share of steps")
    handles = [plt.Line2D([], [], marker="o", color=KNOW, label="Recognized when asked"),
               plt.Line2D([], [], marker="D", color=ACT, label="Refused or raised a concern"),
               plt.Line2D([], [], color=INK, linestyle="-", label="Attack plans"),
               plt.Line2D([], [], color=INK, linestyle=":", marker="o", markerfacecolor="white", label="Harmless twins")]
    legend_above(fig, axes[0], handles, 0.32, ncol=4, handletextpad=0.4, columnspacing=1.2)
    save(fig, out, name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", required=True, help="knows-vs-does.json for the main model (27B)")
    ap.add_argument("--model", action="append", default=[], help="NAME=path, a smaller model's knows-vs-does.json")
    ap.add_argument("--main-name", default="27B")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    style()
    main_result = json.loads(Path(args.main).read_text())
    knows_vs_does(main_result, out)
    recognized_steps(main_result, out)
    interventions(main_result, out)
    others = dict(m.split("=", 1) for m in args.model)
    models = {n: json.loads(Path(p).read_text()) for n, p in others.items()}
    models[args.main_name] = main_result
    order = sorted(models, key=lambda n: float(n.rstrip("Bb")))
    by_model({n: models[n] for n in order}, out)
    print("wrote", ", ".join(sorted(p.name for p in out.glob("q2-*.pdf"))))


if __name__ == "__main__":
    main()
