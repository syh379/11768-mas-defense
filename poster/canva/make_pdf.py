"""Canva-friendly PDF of the poster: the vector background (shapes and outlined figures, no live text) from Chrome,
with every remaining line of text drawn on top as plain Arial at its measured position.

    python make_pdf.py blocks.json background.pdf out.pdf   (run by build.sh)
"""
import io
import json
import re
import sys

from pypdf import PdfReader, PdfWriter
from reportlab.lib.colors import Color
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

FONTS = "/System/Library/Fonts/Supplemental/"
for name, file in (("Arial", "Arial.ttf"), ("Arial-Bold", "Arial Bold.ttf"), ("Arial-Italic", "Arial Italic.ttf"),
                   ("Arial-BoldItalic", "Arial Bold Italic.ttf")):
    pdfmetrics.registerFont(TTFont(name, FONTS + file))
W, H = 48 * 72, 36 * 72
PT = 0.75  # points per CSS pixel
ASCENT = 1854 / 2048  # Arial


def font(s):
    return "Arial" + {(True, True): "-BoldItalic", (True, False): "-Bold", (False, True): "-Italic"}.get(
        (s["weight"] >= 600, s["italic"]), "")


def text_layer(blocks):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(W, H))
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
    c.showPage()
    c.save()
    return PdfReader(buf).pages[0]


def main(blocks_path, background_path, out_path):
    w = PdfWriter(clone_from=background_path)
    w.pages[0].merge_page(text_layer(json.load(open(blocks_path))))
    w.add_metadata({"/Title": "Can Worker Agents Defend Against a Malicious Planner?"})
    w.write(out_path)


if __name__ == "__main__":
    main(*sys.argv[1:])
