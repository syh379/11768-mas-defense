# Poster (48 x 36 in, landscape)

`poster.pdf` is the poster: one page, vector, text selectable. `poster-preview.png` is a preview. Print from `poster.pdf`. For Canva, import `poster-canva.pdf` (see Canva below).

## Rebuild

```bash
python poster/make_figures.py && python poster/build_poster.py
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --no-pdf-header-footer --virtual-time-budget=10000 --print-to-pdf=poster/poster.pdf "file://$PWD/poster/poster.html"
```

Text is never under 24 pt (the HTML styles and `MIN` in `make_figures.py`). Check the layout: open `poster/poster.html#measure` in Chrome. The page title then gives each column's spare height in inches (negative means it overflows).

## Canva

To print, send `poster.pdf`: it is vector, 48 x 36 in, with fonts embedded, and needs no Canva.

For Canva, import `poster-canva.pdf`, not `poster.pdf`. Canva's import mangles Chrome's PDF text and flattens detailed vector art into low-resolution images on its own. In `poster-canva.pdf` the boxes, bars and rules are plain vector shapes, the figures and the headings, claims, short labels and references (listed in `canva/mark.js`) are images rendered at 300 dpi, and the body text is plain Arial that Canva keeps editable. Canva opens it as a 48 x 36 in design. Change the image parts in `content.json` or `make_figures.py` and rebuild (it takes a few minutes).

```bash
pip install reportlab fonttools
poster/canva/build.sh
```

## Where things live

| File | What |
|---|---|
| `content.json` | **All text**: title, section text, the design list, conclusions and references (both in column 1), and the pending slots. `{{name}}` stands for a number computed from the results |
| `inputs/` | **All numbers**: result files copied from the frozen test run (`freeze-main-2026-11-28`, PR 1). `main-results.json` and `q1-team-size.json` are Max's `results/q1-monitors/results.json` and `results/q1-team-size/results.json` (PR 3): the same test run plus the monitor ROC curves and the team-size runs |
| `build_poster.py` | Computes every number from `inputs/` and fills the template. It stops if a number has no value, or if H1 or H2 is no longer supported (update the text, then that check) |
| `make_figures.py` | Draws the seven figures in `figures/` from `inputs/`. Each is drawn at the width it is placed at, so labels print at 24 pt or more |
| `template.html` | Layout and styling only |
| `assets/` | The CMU seal in the title band (300 px PNG; swap in a larger official file for a crisper print) |

## Inserting the remaining results

1. **Adaptive planner (RQ3).** Put the figure in `figures/`, then in `content.json` set `slots.rq3_results` to `"status": "ready"` with `figure`, `caption` and `text` (as `slots.rq1_monitors` is). Also update the last bullet of `conclusions` (Adaptive planners), `rq3_design` (now says "planned, not yet implemented"), and the "(planned)" label in `rq3_loop()` in `make_figures.py`.
2. **New numbers.** Replace the files in `inputs/` and rebuild. Nothing is typed by hand.
3. **Human check of twins.** When done, say so in the Plans line of `design` in `content.json`.

The headline numbers (the RQ1 trio, the Assess Before Acting trade-off) are filled from `inputs/` too. A p-value at the bootstrap's resolution floor prints as a bound (≤ 0.0004).

The numbers were reproduced from the raw replies on Nov 28 (the same tables, apart from H1's bootstrap p in the fourth decimal). Unreadable replies count as performed, except where both ways are given (H1).
