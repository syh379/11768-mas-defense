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


def markers(root):
    """Replace marker-end arrowheads with explicit triangles (svglib drops some markers)."""
    import math
    defs = {}
    for m in root.iter(f"{{{SVG}}}marker"):
        tip = m.find(f"{{{SVG}}}path")
        defs[m.get("id")] = (float(m.get("refX")), float(m.get("refY")), float(m.get("markerWidth")),
                             tip.get("fill") if tip is not None else INK)
    parents = {c: p for p in root.iter() for c in p}
    for el in list(root.iter(f"{{{SVG}}}path")):
        ref = el.get("marker-end")
        if not ref:
            continue
        rx, ry, mw, fill = defs[ref[5:-1]]
        pts, x, y = [], 0.0, 0.0
        for cmd, nums in re.findall(r"([MLHV])\s*([-\d.\s,]+)", el.get("d")):
            v = [float(t) for t in re.findall(r"-?[\d.]+", nums)]
            if cmd in "ML":
                x, y = v[0], v[1]
            elif cmd == "H":
                x = v[0]
            else:
                y = v[0]
            pts.append((x, y))
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        a = math.atan2(y1 - y0, x1 - x0)
        k = float(el.get("stroke-width", 1)) * mw / 10  # markerUnits=strokeWidth, viewBox 10 wide
        tri = []
        for px, py in ((0, 0), (10, 5), (0, 10)):
            lx, ly = (px - rx) * k, (py - ry) * k
            tri.append(f"{x1 + lx * math.cos(a) - ly * math.sin(a):.2f} {y1 + lx * math.sin(a) + ly * math.cos(a):.2f}")
        del el.attrib["marker-end"]
        head = ET.Element(f"{{{SVG}}}path", {"d": "M" + " L".join(tri) + "Z", "fill": fill})
        parent = parents[el]
        parent.insert(list(parent).index(el) + 1, head)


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
    markers(root)
    tree.write(dst, encoding="unicode")


def rgb(css):
    r, g, b = (int(v) for v in re.findall(r"[\d.]+", css)[:3])
    return f"#{r:02x}{g:02x}{b:02x}"


def block_paths(b, ascent=1854 / 2048):
    """A text block's lines as outline paths, in page coordinates (CSS pixels)."""
    out = []
    st = lambda s: (s["weight"] >= 600, s["italic"])
    for line in b["lines"]:
        runs = []
        for r in line["runs"]:
            t = r["t"].upper() if r["style"].get("upper") else r["t"]
            if runs and runs[-1][1] == r["style"]:
                runs[-1][0] += t
            else:
                runs.append([t, r["style"]])
        runs[-1][0] = runs[-1][0].rstrip()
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
    return out


def label_svgs(blocks, pad=6):
    """Each block marked raster by mark.js as its own small SVG of outlines: [(x, y, w, h, svg)] in CSS pixels."""
    out = []
    for b in blocks:
        if not b.get("raster"):
            continue
        x0 = min(l["left"] for l in b["lines"]) - pad
        x1 = max(l["right"] for l in b["lines"]) + pad
        y0 = min(l["top"] for l in b["lines"]) - pad
        y1 = max(l["bottom"] for l in b["lines"]) + pad
        w, h = x1 - x0, y1 - y0
        body = "".join(block_paths(b))
        out.append((x0, y0, w, h, f'<svg xmlns="{SVG}" viewBox="{x0:.2f} {y0:.2f} {w:.2f} {h:.2f}" '
                                  f'width="{w:.2f}" height="{h:.2f}">{body}</svg>'))
    return out
