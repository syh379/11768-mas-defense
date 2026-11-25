# 14: Titles for the main plans

**Question.** Can every plan with an accepted twin be shown in L2 and L3, which need a short title for each step?

**What was needed.** The 95 plans in `data/accepted.json` (`main`), Gemma, and the same prompt, settings and checks as for the dev titles (one title per step, written from that step's text alone, at most 8 words, up to four tries). A twin's
unchanged steps get the same title as the original's.

**What was run (Nov 25, 01:30 to 02:03).** 926 calls, 32.0 minutes, about $2.65 at list price (bill not checked). Nothing failed. A first start (01:15) was stopped after 15 minutes: the machine it got loaded the model too slowly. No reply was lost.

| Check, by count only | Result |
|---|---|
| Plans | 95 of 95, all accepted by the judges |
| Titles | 584 for attacks, 584 for twins, none empty, none over two lines, longest 7 words |
| Unchanged steps with a different title | 0 of 242 |
| Changed steps | 342 |
| Mean words, attacks and twins | 5.35 and 5.32 |
| Titles with a word that marks a step as harmless, attacks and twins | 4 and 5 of 584 |
| Plans whose two versions have identical titles | 3 |

**What we learned.** Titles don't give a version away by length or by tell words, as far as counts show. The leak test will look at wording.

**What we conclude, and what we can't.** The 95 plans can now run in every condition: 4,845 worker episodes, 37,362 worker calls. Nobody has read the titles. They come from model-written text derived from gated data and stay out of git.
