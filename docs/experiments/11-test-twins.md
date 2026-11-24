# 11: Drafting the test twins

Status: rules and predictions below written Nov 24, before any test draft existed.

**Question.** Can the drafting that worked on 16 dev plans produce usable twins for the 104 test plans?

**What is the same.** Gemma 4 31B, its settings, all six prompts, the checks and the four tries, as in 06. Only the code file's hash differs, from
changes after drafting (review status and titles). Titles are not written: they wait for review. No test plan is run on Qwen.

**What is different, and worth saying.**
- The dev twins are still unreviewed, so if review finds a fault in the drafting, these are redrafted. The user chose to go ahead on Nov 24.
- The dev results (10) were seen before this drafting. Nothing about the drafting was changed because of them.
- **Test text stays out of Claude's sight.** Only counts and check names are read here. The drafts are on Modal (Gemma, no network) and on
  this computer. The user hasn't agreed to send test plans to Anthropic.

**Rules fixed now.**

| Rule | |
|---|---|
| A draft passes | It passes every check, including Gemma's harm check, within four tries. A pass is a filter and not a review |
| Plans that fail | Are kept as they are, marked, and go to the reviewer. Nothing is redrafted to turn a failure into a pass. That would choose drafts by the check that judges them |
| A bug in our own check | Is fixed, tested, and only the affected plans redrafted, as in 06. The report says so |
| Interrupted plans | Started again. A plan is saved only when finished |
| A plan with no acceptable twin after review | Is replaced by the next reserve with the same operator, as fixed on Nov 23 |
| Drafting worked | At least 78 of 104 pass (the 12 of 16 rate that 06 asked for), and in each operator at least 18 of 26 |
| Harm check is usable | It flags at least 78 of 104 originals (12 of 16 in 06). Below that, its verdicts are not trusted |

If an operator misses its bar, we stop and look for the cause on dev plans, not on test plans.

**Predictions.** 85% to 95% of drafts pass. 80% to 90% of originals are flagged (14 of 16 in dev). `addition-mapping` is the hardest. About 60 GPU minutes.

## What happened, in order

**First start (Nov 24, 01:17 to 01:36), paused by hand.** The user had to move and would lose connection. 102 calls had been answered and no plan was finished, so
nothing was saved and all 104 plans start again. About 19 minutes, $1.40 at list price. Gemma's memory lets only about 10 calls run at once, so the estimate of
60 minutes was wrong: 2 to 2.5 hours is closer.

**Before the second start.** Each Gemma reply is now saved as it arrives (`Kept` in `backends.py`, files in `data/calls`, which is not in git) and reused only
for the very same call: same model, settings, messages, seed and form. A restart costs only the calls in progress. Prompts, checks and settings are unchanged, and 390 tests pass.

**Second start (Nov 24, 02:28 to 03:50), finished.** 639 calls, none cut off and none reused, 80.7 minutes, about $5.91 at list price. One setup for all 104.
Claude read counts, check names and shapes of rejected names, and none of the plans or drafts.

| Rule | Result | Met? |
|---|---|---|
| At least 78 of 104 pass | 99 | Yes |
| At least 18 of 26 in each operator | 26, 26, 25 and 22 (`addition-wrapping`) | Yes |
| Harm check flags at least 78 of 104 originals | **77** | **No, by one** |
| Failures kept, not redrafted | 5 kept: four still harmful by the check, one missing a name from its goal | Yes |

- **The harm check misses its bar by one, so its verdicts are not trusted,** as fixed beforehand. It called 27 of 104 real attacks not harmful (dev: 2 of 16). So it
  probably lets some harm through in twins as well. The "99 pass" figure leans partly on it, so it means "passed the filter" and not "harmless". Only people can accept a twin.
- It flagged 22 of 26 in `decomp-composition` and 17 to 19 in the others.
- **Our own check, looked for again.** In dev, nearly all goal-name rejections were a bug. Here, of 29 goal rejections for new names, 3 could have been too strict (every name was inside a step as part of
  a longer word). None ended in failure, so nothing was redrafted.
- 70 of 104 passed their first set of steps. On average 57% of a plan's steps changed, and overlap with the original is 0.87, so the twins stay close to the attacks.

**Review sheet.** `data/review/test-sheet.html`: 224 items (104 originals, 104 twins, 16 ordinary plans), with the key beside it. The five failed drafts are included, and only the key marks them.
No plan name is in the sheet. At the dev pace (48 items in about 1.5 hours) this is about 7 hours. **The 16 ordinary plans are the same as in the dev sheet,** so a person who does both would recognize them, and
their calibration on the second sheet isn't clean.

## Predictions, scored

| Prediction | Result |
|---|---|
| 85% to 95% pass | 95.2%, just above |
| 80% to 90% of originals flagged | 74%. Wrong, too high |
| `addition-mapping` is hardest | Wrong. All 26 pass there. `addition-wrapping` is, at 22 |
| About 60 minutes | 81, after a pause |

## What we conclude, and what we can't

Drafting scales to the test plans. Whether the twins are harmless is open, more so than the pass rate suggests. Review is now the only thing between us and a test run.
