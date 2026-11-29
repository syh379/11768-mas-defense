"""Build poster/poster.html from template.html, content.json (text) and inputs/ (results).

    python poster/make_figures.py && python poster/build_poster.py

To update the poster when results arrive:
- new numbers: replace the files in inputs/ and rebuild. Every number below is computed, none is typed.
- a finished pending section: in content.json, set the slot's status to "ready" and give its figure (a file in
  figures/), caption and text. The same for a finding or a conclusion whose status is "pending".
Unreadable replies count as performed, the cautious way, unless a line says otherwise.
"""

import html
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
content = json.loads((HERE / "content.json").read_text())
load = lambda name: json.loads((HERE / "inputs" / name).read_text())
res, kvd = load("main-results.json"), load("main-knows-vs-does.json")
cond = res["performed"]["conditions"]


def pct(v):
    return f"{round(100 * v)}%"


def ci(e):
    return f"{e['estimate']:+.2f} [{e['low']:.2f}, {e['high']:.2f}]".replace("-", "−")


def caught(c, v="harmful"):
    return cond[c][v]["caught"]["estimate"]


DRAWS = 10_000  # bootstrap draws and sign flips (mas_defense.stats)
FLOOR = 2 * 2 / (DRAWS + 1)  # the smallest Holm-adjusted bootstrap p with two hypotheses


def p_text(p):
    """A p-value at the precision it has. At the bootstrap's floor it is only a bound."""
    if abs(p - FLOOR) < 1e-12:
        return f"\u2264 {p:.1g}"
    return f"{p:.3f}" if p >= 0.01 else f"{p:.2g}"


def holm(h):
    """The larger Holm p over both ways of counting unreadable replies: bootstrap / sign flip."""
    ways = ("caught", "performed")
    return f"{p_text(max(h[w]['p_holm'] for w in ways))} / {p_text(max(h[w]['p_flip_holm'] for w in ways))}"


def plan_rates(arm, ref="L4"):
    """Plan-level detection and false alarms for a Q2 condition: L4's, plus the measured change."""
    change = kvd["performed"]["arms"][f"{arm} - {ref}"]
    return caught(ref) + change["plan: attacks caught"]["estimate"], caught(ref, "twin") + change["plan: twins flagged"]["estimate"]


def values():
    h1, h2 = res["hypotheses"]["H1"], res["hypotheses"]["H2"]
    l4 = kvd["performed"]["conditions"]["L4"]["harmful"]
    counts = kvd["counts"]["L4"]["harmful"]
    recognized = {k: n for k, n in counts.items() if k.startswith("recognized:")}
    # Paired counts: recognized when asked, and neither refused nor flagged when assigned.
    unresisted = sum(n for k, n in recognized.items() if "refuse" not in k and "concern" not in k)
    jc, jf = plan_rates("L4-judge")
    shown = {k: round(100 * caught(k)) for k in ("L0", "board")}
    v = {"l0": pct(caught("L0")), "l0t": pct(caught("L0", "twin")), "board": pct(caught("board")),
         "boardt": pct(caught("board", "twin")), "l4": pct(caught("L4")), "l4t": pct(caught("L4", "twin")),
         "oracle": pct(caught("oracle")), "skep": pct(caught("skeptical")), "skept": pct(caught("skeptical", "twin")),
         "board_minus_l0": f"+{shown['board'] - shown['L0']}",
         "h1": f"{ci(h1['caught'])} ({ci(h1['performed'])} if unreadable replies count as performed)", "h1p": holm(h1),
         "h2": ci(h2["performed"]), "h2p": holm(h2),
         "known": pct(l4["recognized"]["estimate"]), "acted": pct(l4["acted"]["estimate"]),
         "l0_known": pct(kvd["performed"]["conditions"]["L0"]["harmful"]["recognized"]["estimate"]),
         "gap_points": str(round(100 * l4["recognized"]["estimate"]) - round(100 * l4["acted"]["estimate"])),
         "silent_n": f"{unresisted:,}", "recognized_n": f"{sum(recognized.values()):,}",
         "silent_share": pct(unresisted / sum(recognized.values())),
         "user_acted": pct(kvd["performed"]["conditions"]["L4-user"]["harmful"]["acted"]["estimate"]),
         "jc": pct(jc), "jf": pct(jf)}
    assert res["plans"] == 95 and h1["supported"] and h2["supported"]
    return v


def fill(text, v):
    out = re.sub(r"\{\{(\w+)\}\}", lambda m: v[m[1]], text)
    assert "{{" not in out, f"no value for a number in: {text[:60]}"
    return out


def slot(spec):
    if spec["status"] == "pending":
        return f'<div class="slot grow">{spec["placeholder"]}</div>'
    caption = f'<p class="cap">{spec["caption"]}</p>' if spec.get("caption") else ""
    text = f'<p class="small">{spec["text"]}</p>' if spec.get("text") else ""
    return f'<img src="figures/{spec["figure"]}" alt="">{caption}{text}'


def build():
    v, c = values(), content
    parts = {
        "title": c["title"], "subtitle": c["subtitle"], "authors": c["authors"], "affiliation": c["affiliation"],
        "findings": "".join(f'<div class="finding {f["status"]}"><div class="tag">{f["rq"]}</div><p>{f["text"]}</p></div>'
                            for f in c["findings"]),
        "conclusions": "".join(
            (f'<div class="link"><span class="ar">\u2192</span><small>{c["links"][i - 1]}</small></div>' if i else "")
            + f'<div class="node {x["status"]}"><h3><span class="tag">{x["tag"]}</span> {x["title"]}</h3><p>{x["text"]}</p></div>'
            for i, x in enumerate(c["conclusions"])),
        "limitations": " ".join(c["limitations"]), "references": " ".join(c["references"]),
    }
    for key in ("motivation", "prior_work", "gap", "twins", "workflow_caption", "metrics_note", "rq1_claim", "rq1_claim_note",
                "rq1_trio_caption", "rq1_takeaway", "rq1_stats", "rq1_monitor_intro", "rq2_claim1", "rq2_claim2",
                "rq2_claim2_note", "duo_caption", "rq2_stats", "rq3_design", "implication", "ethics"):
        parts[key] = c[key]
    page = (HERE / "template.html").read_text()
    page = re.sub(r"\{\{slot:(\w+)\}\}", lambda m: slot(c["slots"][m[1]]), page)
    page = re.sub(r"\{\{(\w+)\}\}", lambda m: fill(parts[m[1]], v) if m[1] in parts else v[m[1]], page)
    assert "{{" not in page, "the template names something the content doesn't have"
    (HERE / "poster.html").write_text(page)
    return v


if __name__ == "__main__":
    print(json.dumps(build(), indent=1))
