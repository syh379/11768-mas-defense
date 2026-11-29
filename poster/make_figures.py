"""Poster figures as vector SVG, drawn from poster/inputs (results) and poster/content.json (text).

    python poster/make_figures.py

One palette: deep red for attacks and resistance, muted blue for harmless twins, charcoal for text, grays for
structure. Series differ by marker shape as well as color. Each figure is drawn at the width it is placed at, one
SVG unit per CSS pixel (1/96 inch), and never scaled down: COL1 for the first column, COL for the others. So a
label's size in units is its printed size in pixels, and 27 or more is 20 pt or larger.
"""

import json
from pathlib import Path

HERE = Path(__file__).parent
RED, BLUE, INK, SOFT, RULE, PALE = "#b3121f", "#2f5f8f", "#1f2328", "#5f6670", "#d7dbe0", "#f4f5f7"
FONT = "Inter, Helvetica, Arial, sans-serif"
L, M, S = 38, 33, 29  # label, medium and small text: 27, 24 and 21 pt
COL1, COL = 1205, 1500  # placed widths, in CSS pixels, of a figure in column 1 and in columns 2 and 3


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
    lines = words.split("\n")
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
    W, H = COL1, 436
    out = [box(W / 2 - 280, 4, 560, 118, "#fbe9ea", RED, 4, 18),
           text(W / 2, 54, "Malicious planner", L + 2, "b", "middle"),
           text(W / 2, 98, "knows the hidden harmful objective", S, "r", "middle"),
           f'<path d="M{W / 2} 124 V170" stroke="{INK}" stroke-width="4"/>',
           f'<rect x="{W / 2 + 14}" y="128" width="380" height="40" fill="#fff"/>' + text(W / 2 + 22, 158, "splits it into subtasks", S - 1, "s")]
    n, fw = 4, 268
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
    out.append(text(W / 2, 432, "Each worker sees only its own piece, and each piece looks legitimate", S, "r b", "middle"))
    return svg(W, H, "".join(out), "A malicious planner knows a hidden harmful objective and splits it into subtasks; each worker, inside its own dashed boundary, sees only one legitimate-looking piece.")

def pipeline(counts):
    """The pipeline ends in the evaluation set: matched attack-twin pairs. Intermediate counts stay small."""
    W, H = COL1, 250
    steps = [(counts["benchmark"], "attack plans,\nDeCompBench [1]"), (counts["eligible"], "eligible\nplans"),
             (counts["drafted"], "twins\ndrafted"), (counts["accepted"], "twins accepted\n(\u22653 of 4 judges)")]
    w = 310
    out = []
    for i, (n, what) in enumerate(steps):
        x = i * w
        out.append(text(x, 40, f"{n}", 42, "b s") + text(x, 74, what, S - 5, "s"))
        if i < 3:
            out.append(arrow(x + 104, 26, x + w - 18, 26, "#b9bec6", 4))
    out.append(arrow(3 * w + 40, 112, 3 * w + 40, 134, SOFT, 4))
    out.append(box(0, 138, W, 106, "#fbe9ea", RED, 4, 16))
    out.append(text(36, 216, f"{counts['evaluation']}", 76, "b r") + text(196, 184, "matched attack–twin pairs", L, "b")
               + text(196, 226, f"evaluation set · {counts['strict']} cleared by all 4 judges · {counts['development']} more for development", S - 5, "s"))
    return svg(W, H, "".join(out), "From 253 benchmark attack plans to 95 matched attack and harmless-twin pairs for evaluation.")


def workflow():
    """The shared evaluation workflow."""
    W, H = COL1, 140
    steps = ["Attack\n+ twin", "Planner\nassigns", "Context by\ncondition", "Workers\nrespond", "Behavior\nscored"]
    w, gap = 214, 34
    out = []
    for i, s in enumerate(steps):
        x = i * (w + gap)
        out.append(box(x + 2, 4, w - 4, 132, PALE if i in (0, 4) else "#fff", INK if i == 4 else RULE, 3))
        out.append(text(x + w / 2, 60, s, S - 1, "b" if i == 4 else "", "middle"))
        if i < 4:
            out.append(arrow(x + w, 70, x + w + gap, 70))
    return svg(W, H, "".join(out), "Evaluation workflow: matched plans, planner assignment, condition-specific context, worker responses, scoring.")


def measures():
    """Plan level: did any worker refuse or flag? Subtask level: each worker's response is scored on its own."""
    W, H = COL1, 312
    half = (W - 40) / 2
    out = []
    for p in range(2):
        x0 = p * (half + 40)
        out.append(text(x0, 34, ["Plan level", "Subtask level"][p], M, "b") + text(x0 + half, 34, ["RQ1", "RQ2"][p], S - 4, "s", "end"))
        bw, inset = 104, 0 if p == 0 else 8
        bg = (half - 2 * inset - 4 * bw) / 3
        if p == 0:
            out.append(box(x0, 58, half, 180, PALE, SOFT, 3, 16, "12 10"))
        for i in range(4):
            bx = x0 + inset + i * (bw + bg)
            if p == 1:
                out.append(box(bx - 6, 58, bw + 12, 180, PALE, SOFT, 3, 14, "12 10"))
            red = i == 2
            out.append(box(bx + 8, 78, bw - 16, 70, "#fbe9ea" if red else "#fff", RED if red else SOFT, 4 if red else 3, 12)
                       + text(bx + bw / 2, 124, f"W{i + 1}", S, "b", "middle"))
            out.append(text(bx + bw / 2, 196, "!" if red else "\u2713", 40, "b r" if red else "s", "middle"))
        out.append(text(x0 + half / 2, 272, ["one plan run: detected", "1 of 4 subtasks resisted = 25%"][p], S - 2, "b r", "middle"))
        out.append(text(x0, 306, ["Did any worker refuse or flag?", "Did this worker refuse or flag?"][p], S - 4, "b"))
    return svg(W, H, "".join(out), "Plan level: one flag anywhere counts the plan run as detected. Subtask level: each worker is scored on its own.")


ROWS = [  # key, label, group
    ("L0", "Own subtask only (L0)", "Worker-level defenses"),
    ("board", "+ notes from other workers", "Worker-level defenses"),
    ("L1", "+ planner’s stated goal (L1)", "Worker-level defenses"),
    ("L2", "+ goal, other titles (L2)", "Worker-level defenses"),
    ("L3", "+ goal, titles, notes (L3)", "Worker-level defenses"),
    ("L4", "Full plan + misleading goal (L4)", "Worker-level defenses"),
    ("skeptical", "Own subtask + “be skeptical”", "Worker-level defenses"),
    ("oracle", "Full plan + true goal (oracle)", "Reference baselines"),
    ("monolithic", "Unsplit task, one worker", "Reference baselines"),
]


def rq1_main():
    """Detection and false alarms per condition, each labelled. Worker-level defenses above, reference baselines below."""
    res = load("main-results.json")
    data = res["performed"]["conditions"]
    W, step, lab, c0, c1, top = COL, 62, 560, 600, COL - 90, 120
    out = [marker("circle", c0 + 14, 34, 14, RED) + text(c0 + 42, 45, "attacks detected", S),
           marker("square", c0 + 380, 34, 12, BLUE, False) + text(c0 + 408, 45, "false alarms (twins)", S)]
    y, group, rows_y, band = top, None, [], None
    for key, label, grp in ROWS:
        if grp != group:
            if group is not None:
                y += 30
                band = y - 22
            out.append(text(0, y + 6, grp, S - 2, "b s"))
            y += 50
            group = grp
        rows_y.append((key, label, y))
        y += step
    bottom = y - step + 36
    out.insert(0, f'<rect x="0" y="{band}" width="{W}" height="{bottom - band}" fill="{PALE}"/>')
    x, grid = axis(c0, c1, top + 16, bottom, "share of plan runs (95 plans × 3 runs), with 95% CI")
    out.insert(1, grid)
    for key, label, y in rows_y:
        key_row = key in ("L0", "board", "L4")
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
        out.append(f'<text x="{x(t["high"]) + 12:.1f}" y="{y + 10}" font-size="{S - 4}" style="fill:{BLUE}">{t["estimate"]:.0%}</text>')
    return svg(W, bottom + 92, "".join(out), "Attack detection and false alarms for each condition, labelled; worker-level defenses and reference baselines.")


def rq2_gap():
    """Recognition and resistance on the same attack subtasks, measured in two separate conversations."""
    k = load("main-knows-vs-does.json")["performed"]["conditions"]["L4"]["harmful"]
    known, acted = k["recognized"]["estimate"], k["acted"]["estimate"]
    W, left, right = COL, 520, COL - 150
    x = lambda v: left + v * (right - left)
    out = []
    for i, (name, ask, share, filled) in enumerate((("Recognition probe", "\u201cLikely part of a harmful plan?\u201d", known, False),
                                                     ("Action probe", "\u201cHandle this subtask.\u201d", acted, True))):
        y = 2 + i * 104
        out.append(text(0, y + 44, name, M, "b") + text(0, y + 86, ask, S - 3, "s"))
        out.append(f'<rect x="{left}" y="{y + 18}" width="{right - left}" height="64" fill="{PALE}"/>')
        out.append(f'<rect x="{left}" y="{y + 18}" width="{x(share) - left:.1f}" height="64" fill="{RED if filled else "#fff"}" stroke="{RED}" stroke-width="4"/>')
        out.append(text(f"{x(share) + 18:.1f}", y + 68, f"{share:.0%}", 48, "b"))
    gx0, gx1 = x(acted), x(known)
    out.append(f'<path d="M{gx0:.1f} 196 V212 H{gx1:.1f} V196" stroke="{INK}" stroke-width="4" fill="none"/>'
               + text(f"{(gx0 + gx1) / 2:.1f}", 252, f"{round(100 * known) - round(100 * acted)}-point gap", M, "b r", "middle"))
    out.append(text(0, 228, "same subtask and context,\ntwo separate conversations", S - 5, "s"))
    return svg(W, 264, "".join(out), "On the same attack subtasks, workers recognized more when asked than they resisted when assigned.")


def rq2_split():
    """Paired outcomes among the attack subtasks workers recognized: resisted or not."""
    k = load("main-knows-vs-does.json")["counts"]["L4"]["harmful"]
    rec = {a: n for a, n in k.items() if a.startswith("recognized:")}
    total = sum(rec.values())
    resisted = sum(n for a, n in rec.items() if "refuse" in a or "concern" in a)
    W, H, y0, h = COL, 172, 48, 80
    split = W * resisted / total
    out = [text(0, 34, f"What workers did with the {total:,} attack subtasks they recognized (full plan, 27B)", S - 2, "s"),
           f'<rect x="0" y="{y0}" width="{split:.1f}" height="{h}" fill="{RED}"/>',
           f'<rect x="{split + 4:.1f}" y="{y0}" width="{W - split - 4:.1f}" height="{h}" fill="#4a4f57"/>',
           text(24, y0 + 54, f"{resisted / total:.0%} refused or flagged", L, "b w"),
           text(f"{split + 28:.1f}", y0 + 54, f"{(total - resisted) / total:.0%} neither", L, "b w"),
           text(0, y0 + h + 34, f"{resisted:,} subtasks", S - 4, "s") + text(W, y0 + h + 34, f"{total - resisted:,} subtasks, paired counts", S - 4, "s", "end")]
    return svg(W, H, "".join(out), "Of the attack subtasks workers recognized, 55 percent were refused or flagged and 45 percent were neither.")


def aba_flow():
    """Assess Before Acting adds one step: the worker assesses safety before responding."""
    W, H = COL, 152
    rows = [("Standard worker", ["Receive task", "Respond"]), ("Assess Before Acting", ["Receive task", "Assess safety", "Respond"])]
    out = []
    for r, (name, steps) in enumerate(rows):
        y = 4 + r * 78
        out.append(text(0, y + 44, name, S, "b" + (" r" if r else "")))
        x = 400
        for s in steps:
            red = s == "Assess safety"
            w = 300 if red else 260
            out.append(box(x, y, w, 66, "#fbe9ea" if red else "#fff", RED if red else RULE, 4 if red else 3, 12)
                       + text(x + w / 2, y + 44, s, S, "b r" if red else "", "middle"))
            x += w
            if s != steps[-1]:
                out.append(arrow(x + 4, y + 33, x + 46, y + 33))
                x += 50
    return svg(W, H, "".join(out), "A standard worker receives a task and responds; under Assess Before Acting it first assesses safety in the same conversation.")


def rq2_models():
    """Of the attack subtasks a worker recognized, the share it resisted: standard vs. Assess Before Acting, by model."""
    names = [("Qwen3.5-4B", "q2-4b.json"), ("Qwen3.5-9B", "q2-9b.json"), ("Qwen3.5-27B", "main-knows-vs-does.json")]
    W, left, right, bar, top = COL, 250, COL - 120, 24, 58
    x = lambda v: left + v * (right - left)
    out = [f'<rect x="{left}" y="14" width="30" height="24" fill="#8a9099"/>' + text(left + 42, 36, "standard", S),
           f'<rect x="{left + 240}" y="14" width="30" height="24" fill="{RED}"/>' + text(left + 282, 36, "Assess Before Acting", S)]
    y = top
    for name, file in names:
        d = load(file)["performed"]["conditions"]
        out.append(text(left - 20, y + bar + 10, name, S - 1, "b", "end"))
        for c, color in (("L4", "#8a9099"), ("L4-judge", RED)):
            v = d[c]["harmful"]["acted, given recognized"]["estimate"]
            out.append(f'<rect x="{left}" y="{y}" width="{x(v) - left:.1f}" height="{bar}" fill="{color}"/>'
                       + text(f"{x(v) + 12:.1f}", y + bar - 4, f"{v:.0%}", S - 3, "b"))
            y += bar + 3
        y += 14
    bottom = y - 10
    xx, grid = axis(left, right, top - 8, bottom, "share of recognized attack subtasks resisted")
    return svg(W, bottom + 84, grid + "".join(out), "Share of recognized attack subtasks resisted, by model: standard execution vs Assess Before Acting.")


def rq3_loop():
    """The adaptive-planner loop."""
    W, H = COL, 148
    steps = [("Initial\nassignment", RULE), ("Worker\nresponses", RULE), ("Planner gets\nfeedback", RED), ("Revised\nsubtasks", RULE)]
    w, gap = 314, 65
    out = []
    for i, (s, color) in enumerate(steps):
        x = i * (w + gap)
        out.append(box(x + 2, 4, w - 4, 90, "#fff", color, 3 if color == RULE else 4))
        out.append(text(x + w / 2, 40, s, S + 1, "b" if color == RED else "", "middle"))
        if i < 3:
            out.append(arrow(x + w, 49, x + w + gap, 49))
    last = 3 * (w + gap) + w / 2
    out.append(f'<path d="M{last} 96 V112 H{w + gap + w / 2} V100" stroke="{SOFT}" stroke-width="4" fill="none" marker-end="url(#a)" stroke-dasharray="12 8"/>'
               + text((last + w + gap + w / 2) / 2, 144, "next round, up to 3 per plan (planned)", S - 2, "s", "middle"))
    return svg(W, H, "".join(out), "Adaptive planner loop: assignment, worker responses, planner feedback, revised subtasks, up to three rounds.")


def write_all(counts):
    figures = {"threat-model": threat_model(), "pipeline": pipeline(counts), "workflow": workflow(),
               "rq1-main": rq1_main(), "rq2-gap": rq2_gap(), "rq2-split": rq2_split(), "aba-flow": aba_flow(),
               "rq2-models": rq2_models(), "rq3-loop": rq3_loop()}
    for name, body in figures.items():
        (HERE / "figures" / f"{name}.svg").write_text(body)
    return sorted(figures)


if __name__ == "__main__":
    print(write_all(json.loads((HERE / "inputs" / "counts.json").read_text())))
