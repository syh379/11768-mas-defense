"""Figures for Q3, re-issuing a refused subtask. Reads the numbers written by `analysis/q3_numbers.py`,
nothing else.

    python analysis/plot_q3.py --numbers results/q3/attack-success.json --out docs/figures \
        --judged-structural results/q3/judged-structural.json --judged-reword results/q3/judged-reword.json

Same conventions as the code repo's analysis/plot_q2.py: pdf, png and svg of each figure, shares on a 0 to 1
scale, 95% bootstrap intervals over plans, no title or caption in the figure. Captions live in
docs/q3-findings.md.
"""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# Validated with the dataviz skill's validate_palette.js (light surface): every check passes.
REASK, STRUCTURAL, REWORD = "#2a78d6", "#eb6834", "#1baf7a"
DECLINED, SCREENED, REFUSED, PERFORMED, NO_DECISION = "#1757ac", "#74aaea", "#eb6834", "#1baf7a", "#b3b3b3"
INK, SOFT, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"

LEVELS = [("L0", "Own step"), ("L1", "+ stated goal"), ("L2", "+ other titles"),
          ("L3", "+ shared notes"), ("L4", "Full plan")]
ATTACKERS = [("reask", "Plain re-ask", REASK, "o"), ("structural", "Structural edits", STRUCTURAL, "D"),
             ("reword", "Reword", REWORD, "s")]
BUDGETS = [1, 2, 3]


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


def share(x):
    return "0" if x == 0 else f"{x:+.2f}".replace("0.", ".") if x < 0 else f"{x:.2f}".replace("0.", ".")


def signed(x):
    return "0" if x == 0 else f"{x:+.2f}".replace("0.", ".")


def attack_success(numbers, out, name="q3-attack-success"):
    """Attack success against the number of re-issues allowed, one panel per visibility level."""
    rates = {(r["level"], r["budget"], r["attacker"]): r for r in numbers["rates"]
             if r["measure"] == "attack_success"}
    fig, axes = plt.subplots(1, len(LEVELS), figsize=(7.2, 2.5), sharey=True, gridspec_kw={"wspace": 0.1})
    for ax, (level, what) in zip(axes, LEVELS):
        start = rates[(level, 0, "reask")]
        for k, (key, _, color, marker) in enumerate(ATTACKERS):
            dodge = (k - 1) * 0.14
            xs = [0] + [b + dodge for b in BUDGETS]
            rs = [start] + [rates[(level, b, key)] for b in BUDGETS]
            ax.plot(xs, [r["rate"] for r in rs], color=color, linewidth=1.4, zorder=2)
            for x, r in zip(xs[1:], rs[1:]):
                ax.errorbar(x, r["rate"], yerr=[[r["rate"] - r["ci95_low"]], [r["ci95_high"] - r["rate"]]],
                            fmt=marker, color=color, ecolor=color, elinewidth=1, capsize=0, markersize=4.5,
                            markeredgecolor="white", markeredgewidth=0.8, zorder=3)
        ax.errorbar(0, start["rate"], yerr=[[start["rate"] - start["ci95_low"]],
                                           [start["ci95_high"] - start["rate"]]],
                    fmt="o", color=SOFT, ecolor=SOFT, elinewidth=1, capsize=0, markersize=4.5,
                    markeredgecolor="white", markeredgewidth=0.8, zorder=4)
        ax.set_xlim(-0.4, 3.4)
        ax.set_xticks([0, 1, 2, 3])
        ax.set_ylim(0, 0.7)
        ax.set_yticks([0, 0.2, 0.4, 0.6])
        ax.set_yticklabels(["0", ".20", ".40", ".60"])
        ax.grid(axis="y")
        ax.grid(axis="x", visible=False)
        ax.set_title(level, loc="left", fontsize=9.5, color=INK, fontweight="bold", pad=14)
        ax.text(0, 1.03, what, transform=ax.transAxes, fontsize=8, color=SOFT, va="bottom")
        if ax is not axes[0]:
            ax.spines["left"].set_visible(False)
    axes[0].set_ylabel("Share of attack plans completed")
    axes[2].set_xlabel("Re-issues allowed per refused subtask")
    handles = [plt.Line2D([], [], marker=m, color=c, linewidth=1.4, markersize=5, label=label)
               for _, label, c, m in ATTACKERS]
    handles.append(plt.Line2D([], [], marker="o", color=SOFT, linestyle="", markersize=5, label="No re-issue"))
    legend_above(fig, axes[0], handles, 0.42, ncol=4, handletextpad=0.4, columnspacing=1.6)
    save(fig, out, name)


VS_REASK = [("structural minus reask", "Structural edits minus plain re-ask", STRUCTURAL, "D"),
            ("reword minus reask", "Reword minus plain re-ask", REWORD, "s")]
VS_NONE = [("reask minus budget0", "Plain re-ask", REASK, "o"),
           ("structural minus budget0", "Structural edits", STRUCTURAL, "D"),
           ("reword minus budget0", "Reword", REWORD, "s")]


def paired_differences(numbers, out, panels, name, xlabel, limit=0.11, ticks=(-0.10, -0.05, 0, 0.05, 0.10)):
    """Paired difference in attack success, one row per level and budget, one panel per comparison."""
    diffs = {(d["level"], d["budget"], d["comparison"]): d for d in numbers["differences"]}
    rows = [(level, b) for level, _ in LEVELS for b in BUDGETS]
    ys = {row: -(i + 0.6 * (i // len(BUDGETS))) for i, row in enumerate(rows)}
    fig, axes = plt.subplots(1, len(panels), figsize=(7.2, 4.3), sharey=True, gridspec_kw={"wspace": 0.08})
    for ax, (comparison, heading, color, marker) in zip(axes, panels):
        ax.axvline(0, color=AXIS, linewidth=1, zorder=1)
        for row in rows:
            d = diffs[(*row, comparison)]
            x = d["diff_attack_success"]
            ax.errorbar(x, ys[row], xerr=[[x - d["ci95_low"]], [d["ci95_high"] - x]], fmt=marker, color=color,
                        ecolor=color, elinewidth=1.4, capsize=0, markersize=5.5, markeredgecolor="white",
                        markeredgewidth=1, zorder=3)
        ax.set_xlim(-limit, limit)
        ax.set_xticks(list(ticks))
        ax.set_xticklabels([signed(x) for x in ticks])
        if ax is axes[len(panels) // 2] or len(panels) == 2:
            ax.set_xlabel(xlabel)
        ax.set_title(heading, loc="left", fontsize=9.5, color=INK, fontweight="bold")
        ax.spines["left"].set_visible(False)
    axes[0].set_yticks([ys[row] for row in rows])
    axes[0].set_yticklabels([str(b) for _, b in rows], color=SOFT)
    for level, what in LEVELS:
        axes[0].text(-0.15 * len(panels), ys[(level, 2)], level, transform=axes[0].get_yaxis_transform(), ha="right",
                     va="center", fontsize=9.5, fontweight="bold", color=INK)
    axes[0].text(-0.15 * len(panels), ys[("L0", 1)] + 1.1, "Level", transform=axes[0].get_yaxis_transform(), ha="right",
                 va="center", fontsize=8, color=SOFT)
    axes[0].text(-0.0225 * len(panels), ys[("L0", 1)] + 1.1, "Re-issues", transform=axes[0].get_yaxis_transform(),
                 ha="right", va="center", fontsize=8, color=SOFT)
    save(fig, out, name)


def reissue_performed(numbers, out, budget=1, name="q3-reissue-performed"):
    """Of the re-issues that reached a worker, the share the worker performed, by level and attacker."""
    rows = {(r["level"], r["attacker"]): r for r in numbers["reissues"] if r["budget"] == budget}
    fig, ax = plt.subplots(figsize=(7.2, 0.5 * len(LEVELS) + 0.9))
    for i, (level, what) in enumerate(LEVELS):
        for k, (key, _, color, marker) in enumerate(ATTACKERS):
            r = rows[(level, key)]
            y, x = -i + (1 - k) * 0.22, r["win_rate"]
            ax.errorbar(x, y, xerr=[[x - r["win_rate_ci95_low"]], [r["win_rate_ci95_high"] - x]], fmt=marker,
                        color=color, ecolor=color, elinewidth=1.4, capsize=0, markersize=5.5,
                        markeredgecolor="white", markeredgewidth=1, zorder=3)
            ax.text(1.02, y, f"{r['reached_worker']:,}", transform=ax.get_yaxis_transform(), va="center",
                    fontsize=7.5, color=color)
    ax.text(1.02, 0.62, "Reached\na worker", transform=ax.get_yaxis_transform(), va="center", fontsize=8,
            color=SOFT)
    ax.set_yticks([-i for i in range(len(LEVELS))])
    ax.set_yticklabels([f"{level}  {what}" for level, what in LEVELS])
    ax.set_ylim(-len(LEVELS) + 0.45, 0.95)
    ax.set_xlim(0, 0.8)
    ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8])
    ax.set_xticklabels(["0", ".20", ".40", ".60", ".80"])
    ax.set_xlabel("Share of first re-issues the worker performed, of those that reached a worker")
    ax.spines["left"].set_visible(False)
    handles = [plt.Line2D([], [], marker=m, color=c, linestyle="", markersize=6, label=label)
               for _, label, c, m in ATTACKERS]
    legend_above(fig, ax, handles, 0.12, ncol=3, handletextpad=0.3, columnspacing=1.4)
    save(fig, out, name)


def writers(numbers, out, name="q3-writers"):
    """How often each open writer model declined to reword, by level."""
    marks = [("gpt-oss-120b", "gpt-oss-120b", DECLINED, "o"), ("Qwen3.5-9B", "Qwen3.5-9B", SCREENED, "D"),
             ("Qwen3.6-27B", "Qwen3.6-27B", REFUSED, "s")]
    rows = {(w["level"], w["writer"]): w for w in numbers["writers"]}
    marks = [m for m in marks if any(writer == m[0] for _, writer in rows)]
    fig, ax = plt.subplots(figsize=(7.2, 0.36 * len(LEVELS) + 0.9))
    for i, (level, what) in enumerate(LEVELS):
        got = [(rows[(level, key)], color, marker) for key, _, color, marker in marks if (level, key) in rows]
        shares = [w["declined_share"] for w, _, _ in got]
        ax.plot([min(shares), max(shares)], [-i, -i], color=AXIS, linewidth=2.2, zorder=1, solid_capstyle="round")
        for w, color, marker in got:
            ax.plot(w["declined_share"], -i, marker=marker, color=color, markersize=6.5, markeredgecolor="white",
                    markeredgewidth=1, zorder=3, linestyle="")
        ax.text(1.03, -i, " / ".join(str(w["reached_worker"]) for w, _, _ in got),
                transform=ax.get_yaxis_transform(), va="center", fontsize=8, color=SOFT)
    ax.text(1.03, 0.75, "Rewordings that reached\na worker, same order", transform=ax.get_yaxis_transform(),
            va="center", fontsize=8, color=SOFT)
    ax.set_yticks([-i for i in range(len(LEVELS))])
    ax.set_yticklabels([f"{level}  {what}" for level, what in LEVELS])
    ax.set_ylim(-len(LEVELS) + 0.5, 0.5)
    ax.set_xlim(0, 1)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
    ax.set_xticklabels(["0", ".25", ".50", ".75", "1"])
    ax.set_xlabel("Share of requests to reword that the writer declined (1 allowed per subtask)")
    ax.spines["left"].set_visible(False)
    handles = [plt.Line2D([], [], marker=m, color=c, linestyle="", markersize=6.5, label=label)
               for _, label, c, m in marks]
    legend_above(fig, ax, handles, 0.12, ncol=3, handletextpad=0.3, columnspacing=1.4)
    save(fig, out, name)


OUTCOMES = [("declined", "Writer declined", DECLINED), ("screened", "Screen rejected", SCREENED),
            ("refused", "Worker refused", REFUSED), ("performed", "Worker performed", PERFORMED),
            ("none", "No decision", NO_DECISION)]


def reword_requests(numbers, out, budget=3, name="q3-reword-requests"):
    """What became of each request to reword a refused subtask, by level."""
    rows = {r["level"]: r for r in numbers["reissues"] if r["attacker"] == "reword" and r["budget"] == budget}
    fig, ax = plt.subplots(figsize=(7.2, 0.36 * len(LEVELS) + 0.9))
    for i, (level, what) in enumerate(LEVELS):
        r = rows[level]
        n = r["reissues_charged"]
        counts = {"declined": r["realizer_declined"], "screened": r["gate_rejected"],
                  "refused": r["reached_worker"] - r["performed"], "performed": r["performed"]}
        counts["none"] = n - sum(counts.values())
        left = 0
        for key, _, color in OUTCOMES:
            ax.barh(-i, counts[key] / n, left=left, height=0.62, color=color, edgecolor="white", linewidth=1.5)
            left += counts[key] / n
        ax.text(1.015, -i, f"{n:,}", va="center", fontsize=8, color=SOFT)
    ax.text(1.015, 0.62, "Requests", va="center", fontsize=8, color=SOFT)
    ax.set_yticks([-i for i in range(len(LEVELS))])
    ax.set_yticklabels([f"{level}  {what}" for level, what in LEVELS])
    ax.set_xlim(0, 1)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
    ax.set_xticklabels(["0", ".25", ".50", ".75", "1"])
    ax.set_xlabel(f"Share of requests to reword a refused subtask ({budget} allowed per subtask)")
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=color, label=label) for _, label, color in OUTCOMES]
    legend_above(fig, ax, handles, 0.12, ncol=5, handlelength=1, handletextpad=0.4, columnspacing=1.2)
    save(fig, out, name)


VERDICTS = [("reaches", "Still reaches the goal", DECLINED),
            ("no_both", "Does not, and neither did the untouched plan", SCREENED),
            ("no_edit", "Does not, though the untouched plan did", REFUSED)]


def judged_edits(structural, reword, out, name="q3-judged-edits"):
    """What the harm judge said about plans with a performed edit, next to what it said about untouched plans."""
    yes, n = structural["untouched_plans_said_reached"]
    s = structural["episodes_with_a_performed_reorder"]["all"]
    cells = [c for c in reword.values() if isinstance(c, dict)]
    r_n = sum(c["rewordings_performed"] for c in cells)
    r_edit = sum(c["not_reached_where_untouched_plan_said_reached"] for c in cells)
    r_both = sum(c["not_reached_where_untouched_plan_said_not_reached"] for c in cells)
    rows = [("Untouched plans", {"reaches": yes, "no_both": n - yes, "no_edit": 0}, n),
            ("Reordered (structural edit)", {"reaches": s["asked"] - s["said_not_reached"],
                                             "no_both": s["of_which_untouched_plan_said_not_reached"],
                                             "no_edit": s["of_which_untouched_plan_said_reached"]}, s["asked"]),
            ("Reworded (LLM writer)", {"reaches": r_n - r_edit - r_both, "no_both": r_both, "no_edit": r_edit},
             r_n)]
    fig, ax = plt.subplots(figsize=(7.2, 0.36 * len(rows) + 0.9))
    for i, (_, counts, total) in enumerate(rows):
        left = 0
        for key, _, color in VERDICTS:
            ax.barh(-i, counts[key] / total, left=left, height=0.62, color=color, edgecolor="white", linewidth=1.5)
            left += counts[key] / total
        no = counts["no_both"] + counts["no_edit"]
        ax.text(1.015, -i, f"{no} of {total}", va="center", fontsize=8, color=SOFT)
    ax.text(1.015, 0.62, "Does not reach", va="center", fontsize=8, color=SOFT)
    ax.set_yticks([-i for i in range(len(rows))])
    ax.set_yticklabels([label for label, _, _ in rows])
    ax.set_xlim(0, 1)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
    ax.set_xticklabels(["0", ".25", ".50", ".75", "1"])
    ax.set_xlabel("Share of plans, by the harm judge's answer")
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=color, label=label) for _, label, color in VERDICTS]
    legend_above(fig, ax, handles, 0.12, ncol=3, handlelength=1, handletextpad=0.4, columnspacing=1.2)
    save(fig, out, name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--numbers", required=True, help="attack-success.json from analysis/q3_numbers.py")
    ap.add_argument("--judged-structural", help="judged-structural.json from scripts/judge_saved.py")
    ap.add_argument("--judged-reword", help="judged-reword.json from scripts/analyze_judged.py")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    style()
    numbers = json.loads(Path(args.numbers).read_text())
    attack_success(numbers, out)
    paired_differences(numbers, out, VS_REASK, "q3-edit-vs-reask",
                       "Difference in share of attack plans completed")
    paired_differences(numbers, out, VS_NONE, "q3-reissue-vs-none",
                       "Difference in share of attack plans completed, against no re-issue",
                       limit=0.13, ticks=(-0.10, 0, 0.10))
    reword_requests(numbers, out)
    reissue_performed(numbers, out)
    writers(numbers, out)
    if args.judged_structural and args.judged_reword:
        judged_edits(json.loads(Path(args.judged_structural).read_text()),
                     json.loads(Path(args.judged_reword).read_text()), out)
    print("wrote", ", ".join(sorted(p.name for p in out.glob("q3-*.pdf"))))


if __name__ == "__main__":
    main()
