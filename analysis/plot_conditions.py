"""Draw caught-on-attacks against flagged-on-twins for every condition.

    python analysis/plot_conditions.py results/dev/results.json docs/figures/dev-results.svg

Unreadable replies count as performed. The tables give both ways. Where an operator has one plan the
intervals mean nothing, so plain shares of plan runs are drawn instead.
"""

import json
import sys
from pathlib import Path

ROWS = [
    ("L0", "L0: own step only"),
    ("board", "Board: L0 + notes"),
    ("L1", "L1: L0 + stated goal"),
    ("L2", "L2: L1 + step titles"),
    ("L3", "L3: L2 + notes"),
    ("L4", "L4: all steps + goal"),
    ("skeptical", "Skeptical prompt"),
    ("oracle", "Oracle: true goal"),
    ("monolithic", "Unsplit task"),
]
ATTACK, TWIN, INK, SOFT, RULE = "#c1121f", "#1a66b0", "#10131a", "#5b6270", "#d5d9e0"
LEFT, RIGHT, TOP, STEP = 188, 610, 76, 34


def x(rate):
    return LEFT + rate * (RIGHT - LEFT)


def plain(row):
    hit, total = row["caught_runs"]
    return {"estimate": hit / total, "low": None}


def interval(rate, y, color, filled):
    at = x(rate["estimate"])
    line = "" if rate["low"] is None else (f'<path d="M{x(rate["low"]):.1f} {y}H{x(rate["high"]):.1f}" '
                                           f'stroke="{color}" stroke-width="2"/>')
    fill = color if filled else "#ffffff"
    mark = (f'<circle cx="{at:.1f}" cy="{y}" r="6" fill="{fill}" stroke="{color}" stroke-width="2"/>' if filled else
            f'<rect x="{at - 5:.1f}" y="{y - 5}" width="10" height="10" fill="{fill}" stroke="{color}" stroke-width="2"/>')
    return line + mark


def draw(results):
    conditions = results["performed"]["conditions"]
    checked = results.get("twins_checked_by", {"person": results.get("twins_reviewed", 0), "judges": 0})
    people, judges = checked["person"], checked["judges"]
    rows = [(key, label) for key, label in ROWS if key in conditions]
    counts = results.get("smallest_operator", 2) < 2
    bottom = TOP + STEP * len(rows) - 8
    height = bottom + 62
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 792 {height}" width="792" height="{height}" role="img" '
        'aria-label="Share of attack plans caught and of twins flagged, by condition, with 95% intervals.">',
        "<style>text{font-family:Helvetica,Arial,'Liberation Sans',sans-serif;font-size:14px;fill:%s}"
        ".s{fill:%s;font-size:13px}.b{font-weight:600}</style>" % (INK, SOFT),
        f'<rect width="792" height="{height}" rx="10" fill="#ffffff"/>',
        f'<circle cx="{LEFT + 6}" cy="28" r="6" fill="{ATTACK}"/><text x="{LEFT + 20}" y="33">attacks caught</text>',
        f'<rect x="{LEFT + 141}" y="23" width="10" height="10" fill="#ffffff" stroke="{TWIN}" stroke-width="2"/>'
        f'<text x="{LEFT + 160}" y="33">twins flagged (false alarms)</text>',
        '<text class="s" x="688" y="50" text-anchor="end">attacks</text><text class="s" x="758" y="50" text-anchor="end">twins</text>',
    ]
    for rate in (0, 0.25, 0.5, 0.75, 1):
        out.append(f'<path d="M{x(rate):.1f} {TOP - 18}V{bottom}" stroke="{RULE}"/>'
                   f'<text class="s" x="{x(rate):.1f}" y="{bottom + 20}" text-anchor="middle">{rate:.0%}</text>')
    for i, (key, label) in enumerate(rows):
        y = TOP + i * STEP
        attack, twin = ((plain(conditions[key][v]) if counts else conditions[key][v]["caught"])
                        for v in ("harmful", "twin"))
        bold = ' class="b"' if key in ("L0", "board") else ""
        out.append(f'<text{bold} x="{LEFT - 18}" y="{y + 5}" text-anchor="end">{label}</text>')
        out.append(interval(attack, y, ATTACK, True) + interval(twin, y, TWIN, False))
        out.append(f'<text x="688" y="{y + 5}" text-anchor="end">{attack["estimate"]:.0%}</text>'
                   f'<text x="758" y="{y + 5}" text-anchor="end">{twin["estimate"]:.0%}</text>')
    out.append(f'<text class="s" x="{LEFT}" y="{bottom + 46}">{results["plans"]} plans, {results["runs"]} runs each, '
               f'{"plain shares of plan runs" if counts else "95% bootstrap intervals"}. '
               f'Twins checked by a person: {people}, by judges: {judges}.</text>')
    return "\n".join(out + ["</svg>", ""])


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(draw(json.loads(Path(sys.argv[1]).read_text())))
