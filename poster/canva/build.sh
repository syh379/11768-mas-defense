#!/bin/bash
# Build poster/poster-canva.pdf, a PDF that Canva imports as a sharp, editable 48 x 36 in design (make_pdf.py says how).
# Run from the repository root after building poster/poster.html. Needs: pip install reportlab fonttools
set -e
CH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUT=$(mktemp -d)
mkdir -p "$OUT/figures"
cp poster/canva/*.js "$OUT/"
[ -d poster/assets ] && cp -R poster/assets "$OUT/assets"
# Canva has Arial with real bold and italic faces; it substitutes Inter and Helvetica badly.
for f in poster/figures/*.svg; do
  sed 's/Inter, Helvetica, Arial, sans-serif/Arial, sans-serif;font-kerning:none;font-variant-ligatures:none/' "$f" > "$OUT/figures/$(basename "$f")"
done
sed -e '/fonts.googleapis/d' -e 's/font-family:Inter,Helvetica,Arial,sans-serif;/font-family:Arial,sans-serif;font-kerning:none;font-variant-ligatures:none;/' poster/poster.html > "$OUT/poster.html"
# 1. measure every text block, box, rule and image
sed 's#</body></html>#<script src="mark.js"></script><script src="extract.js"></script></body></html>#' "$OUT/poster.html" > "$OUT/ex.html"
"$CH" --headless --window-size=4608,3456 --virtual-time-budget=10000 --dump-dom "file://$OUT/ex.html" 2>/dev/null | python3 -c "
import html, re, sys
print(html.unescape(re.search(r'<pre id=\"out\">(.*?)</pre>', sys.stdin.read(), re.S).group(1)))" > "$OUT/layout.json"
# 2. render the figures and the marked labels at 300 dpi
python3 poster/canva/render.py "$OUT/layout.json" "$OUT"
# 3. draw it all
python3 poster/canva/make_pdf.py "$OUT/layout.json" "$OUT" poster/poster-canva.pdf
rm -rf "${OUT:?}"
echo "wrote poster/poster-canva.pdf"
