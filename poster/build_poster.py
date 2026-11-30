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
res, kvd, team = load("main-results.json"), load("main-knows-vs-does.json"), load("q1-team-size.json")
q3 = load("q3-attack-success.json")
cond = res["performed"]["conditions"]
WORKER_SETUPS = ("L0", "L1", "L2", "L3", "L4", "board")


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
    v = {"plans": str(res["plans"]), "l0": pct(caught("L0")), "l0t": pct(caught("L0", "twin")), "board": pct(caught("board")),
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
    # Workers vs. monitors at each worker setup's own false-alarm rate (Max's Q1 analysis). shortfall = monitor - worker.
    mon = res["performed"]["monitors"]
    gains = [-mon["shortfall"][m][c]["estimate"] for m in ("agent", "central") for c in WORKER_SETUPS]
    bg = {m: mon["shortfall"][m]["board"] for m in ("agent", "central")}
    v |= {"auc_agent": f"{mon['area']['agent']['estimate']:.2f}", "auc_central": f"{mon['area']['central']['estimate']:.2f}",
          "gain_min": str(round(100 * min(gains))), "gain_max": str(round(100 * max(gains))),
          "mon_agent": pct(caught("board") + bg["agent"]["estimate"]), "mon_central": pct(caught("board") + bg["central"]["estimate"]),
          "gain_agent": f"+{round(-100 * bg['agent']['estimate'])} [{round(-100 * bg['agent']['high'])}, {round(-100 * bg['agent']['low'])}]",
          "gain_central": f"+{round(-100 * bg['central']['estimate'])} [{round(-100 * bg['central']['high'])}, {round(-100 * bg['central']['low'])}]"}
    # Team size: L0 workers, one worker for the whole plan up to one per step (Max's Q1 analysis).
    t = team["performed"]
    assert team["plans"] == res["plans"] and pct(t["each"]["catch"]["estimate"]) == v["l0"]
    net = t["1"]["net_change_vs_each"]
    v |= {"t1": pct(t["1"]["catch"]["estimate"]), "t1f": pct(t["1"]["false_alarm"]["estimate"]),
          "tn": pct(t["each"]["catch"]["estimate"]), "tnf": pct(t["each"]["false_alarm"]["estimate"]),
          "t1_net": f"+{round(100 * net['estimate'])} points [{round(100 * net['low'])}, {round(100 * net['high'])}]"}
    # Adaptive planner, up to 3 re-issues per refused step (Matthew's Q3). Changes are paired by plan, vs. no re-issue.
    gained = [d["diff_attack_success"] for d in q3["differences"] if d["budget"] == 3 and d["comparison"].endswith("minus budget0")]
    declined = [r["realizer_declined"] / r["reissues_charged"] for r in q3["reissues"] if r["budget"] == 3 and r["attacker"] == "reword"]
    small = [w["declined_share"] for w in q3["writers"] if w["writer"] == "Qwen3.5-9B"]
    v |= {"rq3_gain": str(round(100 * max(gained))), "rq3_decl_min": pct(min(declined)), "rq3_decl_max": pct(max(declined)),
          "rq3_9b_min": pct(min(small)), "rq3_9b_max": pct(max(small))}
    assert res["plans"] == 95 and h1["supported"] and h2["supported"] and min(gains) > 0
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
        "title": c["title"], "subtitle": c["subtitle"], "authors": c["authors"],
        "design": "".join(f'<li><b>{d["lead"]}</b> {d["text"]}</li>' for d in c["design"]),
        "conclusions": "".join(f'<li class="{x["status"]}"><b>{x["lead"]}</b> {x["text"]}</li>' for x in c["conclusions"]),
        "implication": "".join(f"<li>{x}</li>" for x in c["implication"]),
        "references": " ".join(c["references"]),
    }
    for key in ("motivation", "prior_work", "gap", "rq1_claim", "rq1_claim_note",
                "rq1_takeaway", "rq1_monitor_intro", "rq1_claim2", "rq2_claim1", "rq2_claim2",
                "rq2_claim2_note", "duo_caption", "rq2_sizes_caption", "rq3_design", "rq3_claim1", "rq3_claim1_note",
                "rq3_change_caption", "rq3_claim2", "rq3_claim2_note", "rq3_reword_caption", "limitations"):
        parts[key] = c[key]
    page = (HERE / "template.html").read_text()
    page = re.sub(r"\{\{slot:(\w+)\}\}", lambda m: slot(c["slots"][m[1]]), page)
    page = re.sub(r"\{\{(\w+)\}\}", lambda m: fill(parts[m[1]], v) if m[1] in parts else v[m[1]], page)
    assert "{{" not in page, "the template names something the content doesn't have"
    (HERE / "poster.html").write_text(page)
    return v


if __name__ == "__main__":
    print(json.dumps(build(), indent=1))
