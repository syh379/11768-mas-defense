"""Canva-friendly PDF of the poster. Canva's PDF import keeps simple vector shapes and plain text editable, but
flattens detailed vector art into low-resolution images on its own, so:
- the boxes, bars and rules (measured from the page by extract.js) are plain vector shapes
- the figures and the labels marked in mark.js are images rendered at 300 dpi (render.py), sharp in print
- every remaining line of text is plain Arial at its measured position, editable in Canva

    python make_pdf.py layout.json work/ out.pdf   (run by build.sh, after render.py)
"""
import json
import re
import sys
from pathlib import Path

from reportlab.lib.colors import Color
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

FONTS = "/System/Library/Fonts/Supplemental/"
for name, file in (("Arial", "Arial.ttf"), ("Arial-Bold", "Arial Bold.ttf"), ("Arial-Italic", "Arial Italic.ttf"),
                   ("Arial-BoldItalic", "Arial Bold Italic.ttf")):
    pdfmetrics.registerFont(TTFont(name, FONTS + file))
W, H = 48 * 72, 36 * 72
PT = 0.75  # points per CSS pixel
ASCENT = 1854 / 2048  # Arial
SCALE = 300 / 96  # render.py's device pixels per CSS pixel


def color(css):
    v = [float(x) for x in re.findall(r"[\d.]+", css)]
    return Color(v[0] / 255, v[1] / 255, v[2] / 255, v[3] if len(v) > 3 else 1)


def shape(c, s):
    x, y, w, h, r = s["x"] * PT, H - (s["y"] + s["h"]) * PT, s["w"] * PT, s["h"] * PT, s["radius"] * PT
    if s["fill"]:
        c.setFillColor(color(s["fill"]))
        c.roundRect(x, y, w, h, r, stroke=0, fill=1) if r else c.rect(x, y, w, h, stroke=0, fill=1)
    sides = s["sides"]
    if not sides:
        return
    first = next(iter(sides.values()))
    if len(sides) == 4 and all(v == first for v in sides.values()):
        bw = first["w"] * PT
        c.setStrokeColor(color(first["color"]))
        c.setLineWidth(bw)
        c.setDash(3 * bw, 2 * bw) if first["style"] == "dashed" else c.setDash()
        c.roundRect(x + bw / 2, y + bw / 2, w - bw, h - bw, max(r - bw / 2, 0), stroke=1, fill=0)
        c.setDash()
        return
    for side, v in sides.items():  # a single rule: draw it as a thin filled bar
        bw = v["w"] * PT
        c.setFillColor(color(v["color"]))
        bar = {"top": (x, y + h - bw, w, bw), "bottom": (x, y, w, bw), "left": (x, y, bw, h), "right": (x + w - bw, y, bw, h)}[side]
        c.rect(*bar, stroke=0, fill=1)


def picture(c, png, x, y):
    """A rendered PNG with its top left at (x, y) CSS pixels; its size comes from its pixels at 300 dpi."""
    img = ImageReader(png)
    w, h = img.getSize()
    w, h = w / SCALE, h / SCALE
    c.drawImage(img, x * PT, H - (y + h) * PT, w * PT, h * PT, mask="auto")


def font(s):
    return "Arial" + {(True, True): "-BoldItalic", (True, False): "-Bold", (False, True): "-Italic"}.get(
        (s["weight"] >= 600, s["italic"]), "")


def text(c, blocks):
    for b in blocks:
        if b.get("raster"):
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
            width = sum(pdfmetrics.stringWidth(t, font(s), s["size"] * PT) for t, s in runs)
            if b["align"] in ("center", "-webkit-center"):
                x = ((line["left"] + line["right"]) / 2) * PT - width / 2
            elif b["align"] in ("right", "end"):
                x = line["right"] * PT - width
            else:
                x = line["left"] * PT
            y = H - (line["top"] + ASCENT * line["size"]) * PT
            for t, s in runs:
                r, g, bl = (int(v) / 255 for v in re.findall(r"[\d.]+", s["color"])[:3])
                c.setFillColor(Color(r, g, bl))
                c.setFont(font(s), s["size"] * PT)
                c.drawString(x, y, t)
                x += pdfmetrics.stringWidth(t, font(s), s["size"] * PT)


def main(layout_path, work, out_path):
    layout, work = json.loads(Path(layout_path).read_text()), Path(work)
    c = canvas.Canvas(out_path, pagesize=(W, H))
    c.setTitle("Can Worker Agents Defend Against a Malicious Planner?")
    for s in layout["shapes"]:
        shape(c, s)
    rendered = json.loads((work / "png" / "index.json").read_text())
    for im in layout["images"]:
        if im["src"] in rendered["figures"]:
            picture(c, rendered["figures"][im["src"]], im["x"], im["y"])
        else:
            c.drawImage(str(work / im["src"]), im["x"] * PT, H - (im["y"] + im["h"]) * PT, im["w"] * PT, im["h"] * PT,
                        mask="auto")
    for label in rendered["labels"]:
        picture(c, label["png"], label["x"], label["y"])
    text(c, layout["blocks"])
    c.showPage()
    c.save()


if __name__ == "__main__":
    main(*sys.argv[1:])
