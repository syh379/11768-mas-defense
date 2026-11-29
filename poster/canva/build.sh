#!/bin/bash
# Build poster/poster-canva.pdf, a PDF that Canva imports cleanly as a sharp, editable 48 x 36 in design:
# - background: Chrome's vector PDF of the poster with all live text hidden; figure text turned into outlines
# - on top: the poster's text as plain Arial, one string per line and style, which Canva keeps editable
# Run from the repository root after building poster/poster.html. Needs: pip install reportlab pypdf fonttools
set -e
CH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUT=$(mktemp -d)
mkdir -p "$OUT/figures" "$OUT/outlined"
cp poster/canva/*.js "$OUT/"
[ -d poster/assets ] && cp -R poster/assets "$OUT/assets"
# Canva has Arial with real bold and italic faces; it substitutes Inter and Helvetica badly.
for f in poster/figures/*.svg; do
  sed 's/Inter, Helvetica, Arial, sans-serif/Arial, sans-serif;font-kerning:none;font-variant-ligatures:none/' "$f" > "$OUT/figures/$(basename "$f")"
done
sed -e '/fonts.googleapis/d' -e 's/font-family:Inter,Helvetica,Arial,sans-serif;/font-family:Arial,sans-serif;font-kerning:none;font-variant-ligatures:none;/' poster/poster.html > "$OUT/poster.html"
# 1. measure every text block
sed 's#</body></html>#<script src="mark.js"></script><script src="extract.js"></script></body></html>#' "$OUT/poster.html" > "$OUT/ex.html"
"$CH" --headless --window-size=4608,3456 --virtual-time-budget=10000 --dump-dom "file://$OUT/ex.html" 2>/dev/null | python3 -c "
import html, re, sys
print(html.unescape(re.search(r'<pre id=\"out\">(.*?)</pre>', sys.stdin.read(), re.S).group(1)))" > "$OUT/blocks.json"
# 2. outline the figures' text and the marked labels
python3 - "$OUT" <<'PY'
import glob, json, os, sys
sys.path.insert(0, "poster/canva")
from outline import labels_svg, outline_svg
out = sys.argv[1]
for f in glob.glob(f"{out}/figures/*.svg"):
    outline_svg(f, f"{out}/outlined/{os.path.basename(f)}")
labels_svg(json.load(open(f"{out}/blocks.json")), f"{out}/labels.svg")
PY
# 3. the vector background, with the live text hidden
python3 - "$OUT" <<'PY'
import sys
from pathlib import Path
out = Path(sys.argv[1])
s = (out / "poster.html").read_text().replace('src="figures/', 'src="outlined/').replace("</body></html>",
    '<img src="labels.svg" alt="" style="position:absolute;left:0;top:0;width:48in;height:36in"><script src="hide.js"></script></body></html>')
(out / "bg.html").write_text(s)
PY
"$CH" --headless --no-pdf-header-footer --virtual-time-budget=10000 --print-to-pdf="$OUT/bg.pdf" "file://$OUT/bg.html" 2>/dev/null
# 4. the text on top
python3 poster/canva/make_pdf.py "$OUT/blocks.json" "$OUT/bg.pdf" poster/poster-canva.pdf
rm -rf "${OUT:?}"
echo "wrote poster/poster-canva.pdf"
