# Poster (48 x 36 in, landscape)

`poster.pdf` is the poster: one page, vector, text selectable. `poster-preview.png` is a preview. Import the PDF into Canva (Create a design, then Import file) to edit there, or send it to print.

## Rebuild

```bash
python poster/make_figures.py && python poster/build_poster.py
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --no-pdf-header-footer --virtual-time-budget=10000 --print-to-pdf=poster/poster.pdf "file://$PWD/poster/poster.html"
```

Text is never under 24 pt (the HTML styles and `MIN` in `make_figures.py`). Check the layout: open `poster/poster.html#measure` in Chrome. The page title then gives each column's spare height in inches (negative means it overflows).

## Where things live

| File | What |
|---|---|
| `content.json` | **All text**: title, findings banner, section text, bullets, conclusions, references (end of column 1), and the pending slots. `{{name}}` stands for a number computed from the results |
| `inputs/` | **All numbers**: result files copied from the frozen test run (`freeze-main-2026-11-28`, PR 1), and `counts.json` for the dataset pipeline |
| `build_poster.py` | Computes every number from `inputs/` and fills the template. It stops if a number has no value, or if H1 or H2 is no longer supported (update the text, then that check) |
| `make_figures.py` | Draws the nine figures in `figures/` from `inputs/` and `counts.json`. Each is drawn at the width it is placed at, so labels print at 24 pt or more |
| `template.html` | Layout and styling only |

## Inserting the remaining results

1. **Monitors (RQ1).** Put the figure in `figures/`, then in `content.json` set `slots.rq1_monitors` to `"status": "ready"` with `figure`, `caption` and `text`.
2. **Adaptive planner (RQ3).** The same for `slots.rq3_results`. Also update `findings[2]` (banner), `conclusions[3]` (Adaptive robustness), `rq3_design` (now says "planned, not yet implemented"), and the "(planned)" label in `rq3_loop()` in `make_figures.py`.
3. **New numbers.** Replace the files in `inputs/` and rebuild. Nothing is typed by hand.
4. **Human check of twins.** When done, update `metrics_note` in `content.json`.

The headline numbers (the RQ1 trio, the Assess Before Acting trade-off, the 55/45 split) are filled from `inputs/` too. A p-value at the bootstrap's resolution floor prints as a bound (≤ 0.0004).

The numbers were reproduced from the raw replies on Nov 28 (the same tables, apart from H1's bootstrap p in the fourth decimal). Unreadable replies count as performed, except where both ways are given (H1).
