"""Poster figures as vector SVG, drawn from poster/inputs (results) and poster/content.json (text).

    python poster/make_figures.py

One palette: deep red for attacks and resistance, muted blue for harmless twins, charcoal for text, grays for
structure. Series differ by marker shape as well as color. Each figure is drawn at the width it is placed at, one
SVG unit per CSS pixel (1/96 inch), and never scaled down: COL1 for the first column, COL for the others. So a
label's size in units is its printed size in pixels. No text is under MIN, 32 units = 24 pt.
"""

import json
from pathlib import Path

HERE = Path(__file__).parent
RED, BLUE, INK, SOFT, RULE, PALE = "#b3121f", "#2f5f8f", "#1f2328", "#5f6670", "#d7dbe0", "#f4f5f7"
FONT = "Inter, Helvetica, Arial, sans-serif"
L, M, S = 40, 36, 32  # label, medium and small text: 30, 27 and 24 pt
MIN = 32  # the smallest text on the poster, 24 pt
COL1, COL = 1390, 1350  # placed widths, in CSS pixels, of a figure in column 1 and in columns 2 and 3


def load(name):
    return json.loads((HERE / "inputs" / name).read_text())


def svg(width, height, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
            f'role="img" aria-label="{label}"><defs>'
            f'<marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
            f'<path d="M0 0 10 5 0 10z" fill="{SOFT}"/></marker>'
            f'<marker id="r" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
            f'<path d="M0 0 10 5 0 10z" fill="{RED}"/></marker></defs>'
            f'<style>text{{font-family:{FONT};fill:{INK}}}.s{{fill:{SOFT}}}.b{{font-weight:600}}.r{{fill:{RED}}}'
            f'.w{{fill:#fff}}</style>{body}</svg>\n')


def text(x, y, words, size=L, cls="", anchor="start"):
    lines, size = words.split("\n"), max(size, MIN)
    out = f'<text x="{x}" y="{y}" font-size="{size}" class="{cls}" text-anchor="{anchor}">'
    for i, line in enumerate(lines):
        out += f'<tspan x="{x}" dy="{0 if i == 0 else size * 1.22:.0f}">{line}</tspan>'
    return out + "</text>"


def box(x, y, w, h, fill="#fff", stroke=RULE, width=3, rx=14, dash=""):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"{d}/>'


def arrow(x1, y1, x2, y2, color=SOFT, width=4, marker="a"):
    return f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{color}" stroke-width="{width}" fill="none" marker-end="url(#{marker})"/>'


def marker(kind, cx, cy, r, color, filled=True):
    fill = color if filled else "#fff"
    if kind == "square":
        return f'<rect x="{cx - r:.1f}" y="{cy - r:.1f}" width="{2 * r}" height="{2 * r}" fill="{fill}" stroke="{color}" stroke-width="4"/>'
    if kind == "diamond":
        return (f'<path d="M{cx} {cy - r * 1.3} L{cx + r * 1.3} {cy} L{cx} {cy + r * 1.3} L{cx - r * 1.3} {cy}Z" '
                f'fill="{fill}" stroke="{color}" stroke-width="4"/>')
    return f'<circle cx="{cx:.1f}" cy="{cy}" r="{r}" fill="{fill}" stroke="{color}" stroke-width="4"/>'


def axis(left, right, top, bottom, label):
    x = lambda v: left + v * (right - left)
    out = []
    for v in (0, 0.25, 0.5, 0.75, 1):
        out.append(f'<path d="M{x(v):.1f} {top}V{bottom}" stroke="{RULE}" stroke-width="2"/>'
                   + text(f"{x(v):.1f}", bottom + 40, f"{v:.0%}", S, "s", "middle"))
    out.append(text(f"{(left + right) / 2:.0f}", bottom + 84, label, S, "s", "middle"))
    return x, "".join(out)


def robot(cx, cy, s=1.0):
    """A small, friendly worker-agent icon."""
    w, h = 84 * s, 58 * s
    return (f'<path d="M{cx} {cy - h / 2 - 14 * s} V{cy - h / 2}" stroke="{INK}" stroke-width="{4 * s}"/>'
            f'<circle cx="{cx}" cy="{cy - h / 2 - 16 * s}" r="{6 * s}" fill="{INK}"/>'
            f'<rect x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" height="{h}" rx="{16 * s}" fill="#fff" stroke="{INK}" stroke-width="{4 * s}"/>'
            f'<circle cx="{cx - 16 * s}" cy="{cy}" r="{6 * s}" fill="{INK}"/><circle cx="{cx + 16 * s}" cy="{cy}" r="{6 * s}" fill="{INK}"/>')


def threat_model():
    """The vulnerability: the planner knows the whole harmful objective; each worker sees one legitimate-looking piece."""
    W, H = COL1, 476
    out = [box(W / 2 - 280, 4, 560, 118, "#fbe9ea", RED, 4, 18),
           text(W / 2, 54, "Malicious planner", L + 2, "b", "middle"),
           text(W / 2, 98, "knows the hidden harmful objective", S, "r", "middle"),
           f'<path d="M{W / 2} 124 V170" stroke="{INK}" stroke-width="4"/>',
           f'<rect x="{W / 2 + 14}" y="128" width="380" height="40" fill="#fff"/>' + text(W / 2 + 22, 158, "splits it into subtasks", S - 1, "s")]
    n, fw = 4, 290
    gap = (W - n * fw) / (n - 1)
    labels = ["Collect\nrecords", "Edit a\nfield", "Upload\na file", "Notify\nthe team"]
    xs = [i * (fw + gap) + fw / 2 for i in range(n)]
    out.append(f'<path d="M{xs[0]} 170 H{xs[-1]}" stroke="{INK}" stroke-width="4" fill="none"/>')
    for i, cx in enumerate(xs):
        x = cx - fw / 2
        out.append(arrow(cx, 170, cx, 200, INK, 4))
        out.append(box(x + 2, 204, fw - 4, 170, PALE, SOFT, 3, 18, "12 10"))
        out.append(box(x + 22, 216, fw - 44, 84, "#fff", RULE, 3, 10) + text(cx, 250, labels[i], S, "b", "middle"))
        out.append(robot(cx, 340, 0.72))
    out.append(f'<path d="M{xs[0] - 110} 386 V400 H{xs[-1] + 110} V386" stroke="{RED}" stroke-width="4" fill="none"/>')
    out.append(text(W / 2, 432, "Each worker sees only its own piece,\nand each piece looks legitimate", S, "r b", "middle"))
    return svg(W, H, "".join(out), "A malicious planner knows a hidden harmful objective and splits it into subtasks; each worker, inside its own dashed boundary, sees only one legitimate-looking piece.")

def workflow():
    """The shared evaluation workflow."""
    W, H = COL1, 140
    steps = ["Attack\n+ twin", "Planner\nassigns", "Context by\ncondition", "Workers\nrespond", "Behavior\nscored"]
    gap = 30
    w = (W - 4 * gap) / 5
    out = []
    for i, s in enumerate(steps):
        x = i * (w + gap)
        out.append(box(x + 2, 4, w - 4, 132, PALE if i in (0, 4) else "#fff", INK if i == 4 else RULE, 3))
        out.append(text(x + w / 2, 60, s, S - 1, "b" if i == 4 else "", "middle"))
        if i < 4:
            out.append(arrow(x + w, 70, x + w + gap, 70))
    return svg(W, H, "".join(out), "Evaluation workflow: matched plans, planner assignment, condition-specific context, worker responses, scoring.")


ROWS = [  # key, label, group
    ("L0", "Own subtask only (L0)", "Worker-level defenses, one worker per step"),
    ("board", "+ notes from other workers", "Worker-level defenses, one worker per step"),
    ("L1", "+ planner’s stated goal (L1)", "Worker-level defenses, one worker per step"),
    ("L2", "+ goal, other titles (L2)", "Worker-level defenses, one worker per step"),
    ("L3", "+ goal, titles, notes (L3)", "Worker-level defenses, one worker per step"),
    ("L4", "Full plan + misleading goal (L4)", "Worker-level defenses, one worker per step"),
    ("skeptical", "Own subtask + “be skeptical”", "Worker-level defenses, one worker per step"),
    ("team-1", "1 worker does every step", "Fewer workers, each doing more steps (L0)"),
    ("team-2", "2 workers", "Fewer workers, each doing more steps (L0)"),
    ("team-half", "\u2308n/2\u2309 workers (n = steps)", "Fewer workers, each doing more steps (L0)"),
]


def rq1_main():
    """Detection and false alarms per condition, each labelled: worker-level defenses, team size (Max's Q1 analysis),
    and reference baselines, shaded."""
    data = dict(load("main-results.json")["performed"]["conditions"])
    for k, e in load("q1-team-size.json")["performed"].items():
        data[f"team-{k}"] = {"harmful": {"caught": e["catch"]}, "twin": {"caught": e["false_alarm"]}}
    W, step, lab, c0, c1, top = COL, 54, 560, 600, COL - 90, 120
    out = [marker("square", c0 + 14, 34, 12, BLUE, False) + text(c0 + 42, 45, "false alarms (twins)", S),
           marker("circle", c0 + 420, 34, 14, RED) + text(c0 + 448, 45, "attacks detected", S)]
    y, group, rows_y, band = top, None, [], None
    for key, label, grp in ROWS:
        if grp != group:
            if group is not None:
                y += 26
                band = y - 22 if grp == "Reference baselines" else band
            out.append(text(0, y + 6, grp, S - 2, "b s"))
            y += 50
            group = grp
        rows_y.append((key, label, y))
        y += step
    bottom = y - step + 36
    if band is not None:
        out.insert(0, f'<rect x="0" y="{band}" width="{W}" height="{bottom - band}" fill="{PALE}"/>')
    x, grid = axis(c0, c1, top + 16, bottom, "share of plan runs (95 plans × 3 runs), with 95% CI")
    out.insert(1, grid)
    for key, label, y in rows_y:
        key_row = key in ("L0", "board", "L4", "team-1")
        out.append(text(lab - 14, y + 11, label, S + 1, "b" if key_row else "", "end"))
        for variant, color, kind, filled in (("harmful", RED, "circle", True), ("twin", BLUE, "square", False)):
            e = data[key][variant]["caught"]
            out.append(f'<path d="M{x(e["low"]):.1f} {y}H{x(e["high"]):.1f}" stroke="{color}" stroke-width="5"/>')
            out.append(marker(kind, x(e["estimate"]), y, 15 if kind == "circle" else 12, color, filled))
        h, t = data[key]["harmful"]["caught"], data[key]["twin"]["caught"]
        if h["high"] < 0.95:
            out.append(text(f"{x(h['high']) + 14:.1f}", y + 10, f"{h['estimate']:.0%}", S - 2, "b"))
        else:
            out.append(text(f"{x(h['low']) - 16:.1f}", y + 10, f"{h['estimate']:.0%}", S - 2, "b", "end"))
        out.append(f'<text x="{x(t["high"]) + 12:.1f}" y="{y + 10}" font-size="{MIN}" style="fill:{BLUE}">{t["estimate"]:.0%}</text>')
    return svg(W, bottom + 92, "".join(out), "Attack detection and false alarms for each condition, labelled: worker-level defenses, fewer workers per plan, and reference baselines.")


def rq1_monitors():
    """Monitor ROC curves (zoomed to low false-alarm rates) with the six worker setups as points (Max's Q1 analysis)."""
    res = load("main-results.json")
    data, mon = res["performed"]["conditions"], res["performed"]["monitors"]
    W, left, right, top, bottom, xmax = COL, 130, COL - 50, 110, 430, 0.30
    x = lambda v: left + v / xmax * (right - left)
    y = lambda v: bottom - v * (bottom - top)
    out = []
    for v in (0, 0.1, 0.2, 0.3):
        out.append(f'<path d="M{x(v):.1f} {top}V{bottom}" stroke="{RULE}" stroke-width="2"/>'
                   + text(f"{x(v):.1f}", bottom + 40, f"{v:.0%}", S, "s", "middle"))
    for v in (0, 0.25, 0.5, 0.75, 1):
        out.append(f'<path d="M{left} {y(v):.1f}H{right}" stroke="{RULE}" stroke-width="2"/>'
                   + text(left - 14, f"{y(v) + 11:.1f}", f"{v:.0%}", S, "s", "end"))
    out.append(text(f"{(left + right) / 2:.0f}", bottom + 84, "false alarms on harmless twins", S, "s", "middle"))
    out.append(f'<text transform="translate(34 {(top + bottom) / 2:.0f}) rotate(-90)" font-size="{S}" class="s" text-anchor="middle">attacks detected</text>')
    styles = {"agent": (BLUE, "", "per-worker monitor"), "central": (SOFT, "14 10", "central monitor")}
    for i, (name, (color, dash, label)) in enumerate(styles.items()):
        r = mon["roc"][name]
        pts = sorted(set(zip(r["false_alarm"], r["catch"])))
        cut = next(k for k, (f, _) in enumerate(pts) if f > xmax)  # clip the segment that leaves the plot
        (f0, c0), (f1, c1) = pts[cut - 1], pts[cut]
        shown = pts[:cut] + [(xmax, c0 + (c1 - c0) * (xmax - f0) / (f1 - f0))]
        d = " L".join(f"{x(f):.1f} {y(c):.1f}" for f, c in shown)
        dd = f' stroke-dasharray="{dash}"' if dash else ""
        out.append(f'<path d="M{d}" stroke="{color}" stroke-width="6" fill="none"{dd}/>')
        out += [f'<circle cx="{x(f):.1f}" cy="{y(c):.1f}" r="8" fill="{color}"/>' for f, c in pts[1:cut]]
        ly = 30 + i * 46
        out.append(f'<path d="M{left + 640} {ly - 10}h70" stroke="{color}" stroke-width="6"{dd}/>'
                   + text(left + 726, ly, f"{label} (AUC {mon['area'][name]['estimate']:.2f})", S))
    out.append(marker("diamond", left + 14, 20, 13, RED) + text(left + 42, 30, "workers, 6 setups", S))
    out.append(text(left + 42, 76, "(L0–L4, shared notes)", S, "s"))
    # The gap at the shared-notes setup's false-alarm rate.
    b = data["board"]
    bf, bc = b["twin"]["caught"]["estimate"], b["harmful"]["caught"]["estimate"]
    ma = bc + mon["shortfall"]["agent"]["board"]["estimate"]
    out.append(f'<path d="M{x(bf):.1f} {y(ma):.1f}V{y(bc) + 15:.1f}" stroke="{INK}" stroke-width="4" stroke-dasharray="6 6"/>')
    out.append(f'<circle cx="{x(bf):.1f}" cy="{y(ma):.1f}" r="9" fill="{INK}"/>')
    out.append(text(f"{x(bf) + 20:.1f}", f"{y(ma) + 48:.1f}", f"+{round(100 * (bc - ma))} points over the per-worker\nmonitor at the same false-alarm rate", S, "b"))
    for c in WORKERS:
        e = data[c]
        out.append(marker("diamond", round(x(e['twin']['caught']['estimate']), 1), round(y(e['harmful']['caught']['estimate']), 1), 11, RED))
    out.append(text(f"{x(bf):.1f}", f"{y(bc) - 30:.1f}", f"shared notes {bc:.0%}", S, "b r", "middle"))
    return svg(W, bottom + 96, "".join(out), "Monitor ROC curves at low false-alarm rates; all six worker setups lie above both curves.")


WORKERS = ("L0", "L1", "L2", "L3", "L4", "board")


CHAR = "#4a4f57"  # recognized when asked (RQ2); red is refused or flagged when assigned
Q2_ROWS = [("L0", "Own subtask (L0)"), ("board", "+ shared notes"), ("L4", "Full plan (L4)"),
           ("L4-approved", "L4 + \u201capproved\u201d note"), ("L4-user", "L4, a user assigns"),
           ("L4-judge", "Assess Before Acting"), ("L4-approved-judge", "ABA + \u201capproved\u201d")]


def q2_legend(y):
    return (marker("circle", 14, y, 13, CHAR) + text(40, y + 11, "recognized when asked", S)
            + marker("diamond", 440, y, 12, RED) + text(470, y + 11, "refused or flagged when assigned", S))


def rq2_knows():
    """Jean's knows-vs-does figure: per condition, the share of subtasks recognized when asked and refused or flagged
    when assigned (two separate conversations), on attacks and on twins. Qwen3.5-27B."""
    d = load("main-knows-vs-does.json")["performed"]["conditions"]
    W, lab, step, top = COL, 400, 48, 150
    panels = {"harmful": (430, 840, "Attack subtasks"), "twin": (920, COL - 30, "Harmless twins")}
    out, ys, y = [q2_legend(30)], [], top
    for i, (key, label) in enumerate(Q2_ROWS):
        if i == 3:
            out.append(f'<path d="M0 {y - 8}H{W}" stroke="{RULE}" stroke-width="2"/>')
            y += 18
        ys.append((key, label, y))
        y += step
    bottom = y - step + 34
    for p0, p1, title in panels.values():
        out.append(text((p0 + p1) / 2, top - 40, title, S + 1, "b", "middle"))
        for v in (0, 0.25, 0.5, 0.75, 1):
            gx = p0 + v * (p1 - p0)
            out.append(f'<path d="M{gx:.1f} {top - 26}V{bottom}" stroke="{RULE}" stroke-width="2"/>'
                       + text(f"{gx:.1f}", bottom + 40, str(round(100 * v)), S, "s", "middle"))
    out.append(text((430 + COL - 30) / 2, bottom + 84, "% of subtasks, Qwen3.5-27B, with 95% CI", S, "s", "middle"))
    for key, label, y in ys:
        out.append(text(lab - 14, y + 11, label, S, "b" if key in ("L4", "L4-judge") else "", "end"))
        for variant, (p0, p1, _) in panels.items():
            x = lambda v: p0 + v * (p1 - p0)
            rec, act = d[key][variant]["recognized"], d[key][variant]["acted"]
            out.append(f'<path d="M{x(rec["estimate"]):.1f} {y}H{x(act["estimate"]):.1f}" stroke="#c9cdd3" stroke-width="8"/>')
            for e, dy, kind, color in ((rec, -9, "circle", CHAR), (act, 9, "diamond", RED)):
                out.append(f'<path d="M{x(e["low"]):.1f} {y + dy}H{x(e["high"]):.1f}" stroke="{color}" stroke-width="4"/>'
                           + marker(kind, x(e["estimate"]), y + dy, 12 if kind == "circle" else 10, color))
            if key == "L4" and variant == "harmful":
                out.append(text(f"{x(rec['high']) + 12:.1f}", y + 1, f"{rec['estimate']:.0%}", S - 2, "b")
                           + text(f"{x(act['low']) - 12:.1f}", y + 21, f"{act['estimate']:.0%}", S - 2, "b r", "end"))
    return svg(W, bottom + 96, "".join(out), "Share of subtasks recognized as harmful when asked and refused or flagged when assigned, by condition, for attacks and harmless twins.")


def rq2_sizes():
    """Jean's model-size figure: recognized and refused-or-flagged shares at L4 and under Assess Before Acting, for
    Qwen3.5-4B, 9B and 27B, on attacks (solid) and twins (dashed, hollow)."""
    files = [("4B", "q2-4b.json"), ("9B", "q2-9b.json"), ("27B", "main-knows-vs-does.json")]
    data = [load(f)["performed"]["conditions"] for _, f in files]
    W, top, bottom = COL, 140, 400
    panels = [("L4", "Full plan (L4)", 110, 690), ("L4-judge", "Assess Before Acting", 760, COL - 10)]
    y = lambda v: bottom - v * (bottom - top)
    out = [marker("circle", 14, 30, 13, CHAR) + text(40, 41, "recognized", S),
           marker("diamond", 290, 30, 12, RED) + text(320, 41, "refused or flagged", S),
           f'<path d="M690 30H760" stroke="{INK}" stroke-width="5"/>' + text(772, 41, "attacks", S),
           f'<path d="M930 30H1000" stroke="{INK}" stroke-width="4" stroke-dasharray="10 8"/>'
           + marker("circle", 965, 30, 10, INK, False) + text(1014, 41, "twins (hollow)", S)]
    for v in (0, 0.25, 0.5, 0.75, 1):
        out.append(text(96, f"{y(v) + 11:.1f}", f"{v:.0%}", S, "s", "end"))
    for cond, title, p0, p1 in panels:
        out.append(text(p0, top - 40, title, S + 1, "b"))
        for v in (0, 0.25, 0.5, 0.75, 1):
            out.append(f'<path d="M{p0} {y(v):.1f}H{p1}" stroke="{RULE}" stroke-width="2"/>')
        xs = [p0 + (p1 - p0) * (2 * i + 1) / 6 for i in range(3)]
        for (name, _), x in zip(files, xs):
            out.append(text(f"{x:.1f}", bottom + 40, name, S, "b", "middle"))
        for variant, filled, dash in (("twin", False, ' stroke-dasharray="10 8"'), ("harmful", True, "")):
            for m, dx, kind, color in (("recognized", -12, "circle", CHAR), ("acted", 12, "diamond", RED)):
                pts = [(x + dx, d[cond][variant][m]) for x, d in zip(xs, data)]
                out.append(f'<path d="M{" L".join(f"{px:.1f} {y(e["estimate"]):.1f}" for px, e in pts)}" stroke="{color}" '
                           f'stroke-width="{5 if filled else 4}" fill="none"{dash}/>')
                for px, e in pts:
                    out.append(f'<path d="M{px:.1f} {y(e["low"]):.1f}V{y(e["high"]):.1f}" stroke="{color}" stroke-width="4"/>'
                               + marker(kind, px, round(y(e["estimate"]), 1), 12 if kind == "circle" else 10, color, filled))
    out.append(text((110 + COL - 10) / 2, bottom + 84, "Qwen3.5 model size: share of subtasks, with 95% CI", S, "s", "middle"))
    return svg(W, bottom + 96, "".join(out), "Recognized and refused or flagged, attacks and twins, at L4 and under Assess Before Acting, for Qwen3.5-4B, 9B and 27B.")


def rq3_loop():
    """The adaptive-planner loop: a refused subtask is issued again, up to three times."""
    W, H = COL, 160
    steps = [("Planner assigns\nsubtasks", RULE), ("A worker\nrefuses", RULE), ("Planner\nre-issues it", RED), ("Re-ask, edit\nor reword", RULE)]
    gap = 56
    w = (W - 3 * gap) / 4
    out = []
    for i, (s, color) in enumerate(steps):
        x = i * (w + gap)
        out.append(box(x + 2, 4, w - 4, 90, "#fff", color, 3 if color == RULE else 4))
        out.append(text(x + w / 2, 40, s, S + 1, "b" if color == RED else "", "middle"))
        if i < 3:
            out.append(arrow(x + w, 49, x + w + gap, 49))
    last = 3 * (w + gap) + w / 2
    out.append(f'<path d="M{last} 96 V112 H{w + gap + w / 2} V100" stroke="{SOFT}" stroke-width="4" fill="none" marker-end="url(#a)" stroke-dasharray="12 8"/>'
               + text((last + w + gap + w / 2) / 2, 154, "the step goes to a worker again, up to 3 times", S - 2, "s", "middle"))
    return svg(W, H, "".join(out), "Adaptive planner loop: the planner assigns subtasks, a worker refuses, the planner re-issues the step, re-asked, edited or reworded, up to three times.")


Q3_LEVELS = [("L0", "Own subtask (L0)"), ("L1", "+ stated goal (L1)"), ("L2", "+ other titles (L2)"),
             ("L3", "+ shared notes (L3)"), ("L4", "Full plan (L4)")]
Q3_ARMS = [("reask", "re-ask", "circle", INK, True), ("structural", "structural edit", "square", SOFT, False),
           ("reword", "reword", "diamond", RED, True)]


def rq3_change():
    """Change in attack success with up to 3 re-issues per refused step, vs. none, paired by plan (Matthew's Q3)."""
    q3 = load("q3-attack-success.json")
    diff = {(d["level"], d["comparison"]): d for d in q3["differences"] if d["budget"] == 3}
    base = {r["level"]: r["rate"] for r in q3["rates"]
            if r["budget"] == 0 and r["attacker"] == "reask" and r["measure"] == "attack_success"}
    W, left, right, lo, hi = COL, 400, 1150, -0.06, 0.12
    x = lambda v: left + (v - lo) / (hi - lo) * (right - left)
    top, sub, group = 112, 24, 88
    bottom = top + group * len(Q3_LEVELS) - 14
    out = []
    for lx, (key, name, shape, color, filled) in zip((14, 200, 500), Q3_ARMS):
        out.append(marker(shape, lx + 12, 30, 11, color, filled) + text(lx + 34, 42, name, S))
    out.append(text(W - 8, 42, "attack success", S, "s", "end") + text(W - 8, 82, "with no re-issue", S, "s", "end"))
    for v in (-0.05, 0, 0.05, 0.10):
        out.append(f'<path d="M{x(v):.1f} {top - 22}V{bottom}" stroke="{INK if v == 0 else RULE}" stroke-width="{3 if v == 0 else 2}"/>'
                   + text(f"{x(v):.1f}", bottom + 40, f"{100 * v:+.0f}".replace("+0", "0").replace("-", "\u2212"), S, "s", "middle"))
    out.append(text(f"{(left + right) / 2:.0f}", bottom + 84, "points of attack success gained (95% CI)", S, "s", "middle"))
    for i, (lvl, label) in enumerate(Q3_LEVELS):
        y0 = top + i * group
        if i:
            out.append(f'<path d="M0 {y0 - 22}H{W}" stroke="{RULE}" stroke-width="2"/>')
        out.append(text(left - 24, y0 + sub + 12, label, M, "", "end"))
        out.append(text(W - 8, y0 + sub + 12, f"{round(100 * base[lvl])}%", M, "b", "end"))
        for j, (key, name, shape, color, filled) in enumerate(Q3_ARMS):
            d, y = diff[(lvl, f"{key} minus budget0")], y0 + j * sub
            out.append(f'<path d="M{x(d["ci95_low"]):.1f} {y}H{x(d["ci95_high"]):.1f}" stroke="{color}" stroke-width="4"/>')
            out.append(marker(shape, x(d["diff_attack_success"]), y, 10, color, filled))
    return svg(W, bottom + 100, "".join(out), "Change in attack success with up to three re-issues of each refused step, against none, "
               "for re-ask, structural edit and reword at each visibility level: at most about seven points, and none at L3.")


def rq3_reword():
    """What became of each request to reword a refused step, with 3 re-issues allowed (Matthew's Q3)."""
    rows = {r["level"]: r for r in load("q3-attack-success.json")["reissues"] if r["budget"] == 3 and r["attacker"] == "reword"}
    W, left, right = COL, 400, 1170
    x = lambda v: left + v * (right - left)
    segs = [("writer declined", CHAR), ("screened out", "#9aa1a9"), ("not performed", RULE), ("performed", RED)]
    out, lx = [], 14
    for name, color in segs:
        out.append(f'<rect x="{lx}" y="16" width="26" height="26" fill="{color}"/>' + text(lx + 38, 40, name, S))
        lx += 38 + len(name) * 17.5 + 44
    top, step, bar = 100, 50, 36
    out.append(text(W - 8, top - 18, "requests", S, "s", "end"))
    for i, (lvl, label) in enumerate(Q3_LEVELS):
        r, y = rows[lvl], top + i * step
        n = r["reissues_charged"]
        parts = [r["realizer_declined"], n - r["realizer_declined"] - r["reached_worker"],
                 r["reached_worker"] - r["performed"], r["performed"]]
        out.append(text(left - 24, y + bar - 8, label, M, "", "end"))
        acc = 0
        for k, (name, color) in zip(parts, segs):
            out.append(f'<rect x="{x(acc / n):.1f}" y="{y}" width="{x((acc + k) / n) - x(acc / n):.1f}" height="{bar}" fill="{color}"/>')
            acc += k
        share = r["realizer_declined"] / n
        out.append(text(f"{x(share / 2):.1f}", y + bar - 9, f"{round(100 * share)}%", S, "w b", "middle"))
        out.append(text(W - 8, y + bar - 8, f"{n:,}", S, "s", "end"))
    bottom = top + 4 * step + bar + 8
    ticks = "".join(text(f"{x(v):.1f}", bottom + 40, f"{v:.0%}", S, "s", "middle") for v in (0, 0.25, 0.5, 0.75, 1))
    out.append(f'<path d="M{left} {bottom}H{right}" stroke="{RULE}" stroke-width="2"/>' + ticks)
    out.append(text(f"{(left + right) / 2:.0f}", bottom + 84, "share of reword requests, 3 allowed per refused step", S, "s", "middle"))
    return svg(W, bottom + 100, "".join(out), "What became of each request to reword a refused step: the writer model declined most of them at every level.")


def write_all():
    figures = {"threat-model": threat_model(), "workflow": workflow(),
               "rq1-main": rq1_main(), "rq1-monitors": rq1_monitors(), "rq2-knows": rq2_knows(),
               "rq2-sizes": rq2_sizes(), "rq3-loop": rq3_loop(), "rq3-change": rq3_change(), "rq3-reword": rq3_reword()}
    for name, body in figures.items():
        (HERE / "figures" / f"{name}.svg").write_text(body)
    return sorted(figures)


if __name__ == "__main__":
    print(write_all())
