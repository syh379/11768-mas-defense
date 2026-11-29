"""Turn text into vector outlines (Arial), so Canva shows it exactly and sharply instead of re-flowing it.

outline_svg(src, dst): every <text> in one of make_figures.py's SVGs becomes a <path>.
labels_svg(blocks, dst): the text blocks marked raster by mark.js, as one page-sized SVG of outlines.
"""
import re
import xml.etree.ElementTree as ET

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

DIR = "/System/Library/Fonts/Supplemental/"
FACES = {(False, False): "Arial.ttf", (True, False): "Arial Bold.ttf", (False, True): "Arial Italic.ttf",
         (True, True): "Arial Bold Italic.ttf"}
_fonts = {}
SVG = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG)
# make_figures.py's text classes
INK, SOFT, RED = "#1f2328", "#5f6670", "#b3121f"


def face(bold, italic):
    key = (bool(bold), bool(italic))
    if key not in _fonts:
        f = TTFont(DIR + FACES[key])
        _fonts[key] = (f, f.getGlyphSet(), f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm)
    return _fonts[key]


def width(text, size, bold=False, italic=False):
    font, _, cmap, hmtx, upm = face(bold, italic)
    return sum(hmtx[cmap.get(ord(ch), ".notdef")][0] for ch in text) * size / upm


def path(text, x, y, size, bold=False, italic=False):
    """SVG path data for text whose baseline starts at (x, y), in user units."""
    font, glyphs, cmap, hmtx, upm = face(bold, italic)
    pen = SVGPathPen(glyphs)
    s = size / upm
    for ch in text:
        name = cmap.get(ord(ch), ".notdef")
        glyphs[name].draw(TransformPen(pen, (s, 0, 0, -s, x, y)))
        x += hmtx[name][0] * s
    return pen.getCommands()


def anchored(text, x, size, anchor, bold, italic=False):
    w = width(text, size, bold, italic)
    return x - (w / 2 if anchor == "middle" else w if anchor == "end" else 0)


def outline_svg(src, dst):
    tree = ET.parse(src)
    root = tree.getroot()
    parents = {c: p for p in root.iter() for c in p}
    for t in list(root.iter(f"{{{SVG}}}text")):
        cls = (t.get("class") or "").split()
        size = float(t.get("font-size"))
        bold = "b" in cls
        fill = (re.search(r"fill:\s*([^;]+)", t.get("style") or "") or [None, None])[1] or (
            "#fff" if "w" in cls else RED if "r" in cls else SOFT if "s" in cls else INK)
        anchor = t.get("text-anchor") or "start"
        x, y = float(t.get("x")), float(t.get("y"))
        lines = [(float(s.get("x", x)), float(s.get("dy", 0)), s.text or "") for s in t.findall(f"{{{SVG}}}tspan")]
        if not lines:
            lines = [(x, 0, t.text or "")]
        d = []
        for lx, dy, words in lines:
            y += dy
            d.append(path(words, anchored(words, lx, size, anchor, bold), y, size, bold))
        p = ET.Element(f"{{{SVG}}}path", {"d": " ".join(d), "fill": fill})
        parent = parents[t]
        parent.insert(list(parent).index(t), p)
        parent.remove(t)
    tree.write(dst, encoding="unicode")


def rgb(css):
    r, g, b = (int(v) for v in re.findall(r"[\d.]+", css)[:3])
    return f"#{r:02x}{g:02x}{b:02x}"


def labels_svg(blocks, dst, w=4608, h=3456, ascent=1854 / 2048):
    out = []
    for b in blocks:
        if not b.get("raster"):
            continue
        for line in b["lines"]:
            runs = []
            for r in line["runs"]:
                t = r["t"].upper() if r["style"].get("upper") else r["t"]
                if runs and runs[-1][1] == r["style"]:
                    runs[-1][0] += t
                else:
                    runs.append([t, r["style"]])
            runs[-1][0] = runs[-1][0].rstrip()
            st = lambda s: (s["weight"] >= 600, s["italic"])
            total = sum(width(t, s["size"], *st(s)) for t, s in runs)
            if b["align"] in ("center", "-webkit-center"):
                x = (line["left"] + line["right"]) / 2 - total / 2
            elif b["align"] in ("right", "end"):
                x = line["right"] - total
            else:
                x = line["left"]
            y = line["top"] + ascent * line["size"]
            for t, s in runs:
                out.append(f'<path fill="{rgb(s["color"])}" d="{path(t, x, y, s["size"], *st(s))}"/>')
                x += width(t, s["size"], *st(s))
    open(dst, "w").write(f'<svg xmlns="{SVG}" viewBox="0 0 {w} {h}" width="{w}" height="{h}">{"".join(out)}</svg>')
