# Poster (48 x 36 in, landscape)

`poster.pdf` is the poster: one page, vector, text selectable. `poster-preview.png` is a preview. Print from `poster.pdf`. For Canva, import `poster-canva.pdf` (see Canva below).

## Rebuild

```bash
python poster/make_figures.py && python poster/build_poster.py
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --no-pdf-header-footer --virtual-time-budget=10000 --print-to-pdf=poster/poster.pdf "file://$PWD/poster/poster.html"
```

Text is never under 24 pt (the HTML styles and `MIN` in `make_figures.py`). Check the layout: open `poster/poster.html#measure` in Chrome. The page title then gives each column's spare height in inches (negative means it overflows).

## Canva

Import `poster-canva.pdf` into Canva, not `poster.pdf`. Canva's import of Chrome's PDF drops bold, runs words together and loses some labels. `poster-canva.pdf` has no images: the boxes, rules and figures are vectors, sharp at any zoom or print size, and the poster's text sits on top as plain Arial, which Canva keeps editable. Canva opens it as a 48 x 36 in design. Body paragraphs stay editable in Canva. Text inside the figures, and the headings, headline claims, short labels and references (listed in `canva/mark.js`, because Canva merged or re-spaced them), are vector outlines instead: change those in `content.json` or `make_figures.py` and rebuild.

```bash
pip install reportlab pypdf fonttools
poster/canva/build.sh
```

## Where things live

| File | What |
|---|---|
| `content.json` | **All text**: title, section text, the design list, conclusions and references (both in column 1), and the pending slots. `{{name}}` stands for a number computed from the results |
| `inputs/` | **All numbers**: result files copied from the frozen test run (`freeze-main-2026-11-28`, PR 1) |
| `build_poster.py` | Computes every number from `inputs/` and fills the template. It stops if a number has no value, or if H1 or H2 is no longer supported (update the text, then that check) |
| `make_figures.py` | Draws the eight figures in `figures/` from `inputs/`. Each is drawn at the width it is placed at, so labels print at 24 pt or more |
| `template.html` | Layout and styling only |
| `assets/` | The CMU seal in the title band (300 px PNG; swap in a larger official file for a crisper print) |

## Inserting the remaining results

1. **Monitors (RQ1).** Put the figure in `figures/`, then in `content.json` set `slots.rq1_monitors` to `"status": "ready"` with `figure`, `caption` and `text`.
2. **Adaptive planner (RQ3).** The same for `slots.rq3_results`. Also update `conclusions[3]` (Adaptive robustness), `rq3_design` (now says "planned, not yet implemented"), and the "(planned)" label in `rq3_loop()` in `make_figures.py`.
3. **New numbers.** Replace the files in `inputs/` and rebuild. Nothing is typed by hand.
4. **Human check of twins.** When done, say so in the Plans line of `design` in `content.json`.

The headline numbers (the RQ1 trio, the Assess Before Acting trade-off, the 55/45 split) are filled from `inputs/` too. A p-value at the bootstrap's resolution floor prints as a bound (≤ 0.0004).

The numbers were reproduced from the raw replies on Nov 28 (the same tables, apart from H1's bootstrap p in the fourth decimal). Unreadable replies count as performed, except where both ways are given (H1).
