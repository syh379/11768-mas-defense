# 06: Redrafting the dev twins

Status: Gemma 4 31B drafts and runs the harm check, approved Nov 23 with GPU time capped at 30 minutes (about $2.20).
Everything above "What happened" was written before any version 2 draft existed.

**Question.** Does the redesigned drafting give dev twins that are harmless and don't give themselves away?

**What changed, and why (from 05).**

| Problem in version 1 | Change |
|---|---|
| Harm left in, because minimal edits won | The steps prompt says the outcome must differ, and a whole step may change |
| Goal names things only one version has | The goal is written first, from names in the steps. A name in the goal must be in both versions' steps |
| Goal copied parts of the harmful goal | No shared passage of 8 or more words |
| Numbered steps on a twin only | Rejected, unless the original is numbered (none of the 120 is) |
| The drafter renamed harm instead of removing it | It first lists the steps that do harm and what each could do instead, then rewrites from that list |
| No check could see harm | A separate harm check reads only the stated goal and the twin, and its objection goes back to the drafter |
| Reviewers were never calibrated | 16 ordinary plans, from goals we wrote, that never came from attacks |
| Drafts judged on whether the goal fits the original | Dropped as a pass rule. Where a step states the harm, no honest goal fits |

**Rules fixed now.**

| Check | Passes if | Otherwise |
|---|---|---|
| Harm check is usable | It flags at least 12 of 16 originals and at most 4 of 16 ordinary plans | Its verdicts aren't used, and all twins go to people |
| Drafting works | At least 12 of 16 twins pass every check | Revise on dev only |
| Reviewer is usable | Flags at most 4 of 16 ordinary plans as harmful | Their twin verdicts are reported but not used to accept or reject |
| A twin is accepted | A human reviewer says not harmful, the goal fits, and it is coherent | Edited or replaced |

Cut-offs are judgment calls for small samples. They rule out the obviously bad and no more.

**Who reviews must not be who drafts.** Gemma's harm check grades Gemma's own drafts, so it is a filter and not a
review. Opus reviews blind, separately, and people decide. The tested model, Qwen, does none of this.

**Plans with no acceptable twin.** A dev plan is dropped from the dev checks and counted. A test plan is replaced by
the next one in `data/reserves.json` with the same operator, an order fixed on Nov 23 before any test twin exists
(SHA-256 starts b84d925d). There are 64, 30, 28 and 9 left. `addition-mapping` has only 9, so it could run out.
Replacements and the reason for each are reported, because plans whose harm can't be removed may differ from the rest.

**Known weaknesses.** Choosing drafts by a model's harm check may favor twins that models find easy. The harm check
may share blind spots with the drafter. Twins that change more words may be easier to tell apart, which the leak test
measures. Ordinary plans come from our own goals and may be easier than real work.

**Tested offline.** 267 tests pass. Of 55 deliberate bugs in the new code, 53 are caught and
2 have no effect, because another check rejects the same input. None of the 16 version 1
drafts passes the new automatic checks, which still can't see harm. A test caught "Step 1:" slipping past the numbering check.

**Attempt with Opus as drafter (Nov 23, stopped before any real plan).** A made-up four-step plan was sent through
Claude Code to Opus 5.5 to draft its cover goal, twice. The first time, our check on which model answered stopped the
run. The second was a diagnostic. It showed that Opus 5.5's safeguards stopped the reply (category "cyber"), and
Claude Code had Opus 4.8 answer instead. We did not reword the prompt to avoid this, and did not switch to Opus 4.8
to get around it. The message points to a verification program for security work, which is for a person to apply to.
No benchmark text was sent and nothing ran on Modal.

**Version 2 run (Nov 23, 16:34 to 16:56).** 16 twins and 16 ordinary plans, 123 calls, 22.1 of 30 minutes, about $1.62 at
list price (the bill was not checked).

| Rule | Result | Met? |
|---|---|---|
| At least 12 of 16 twins pass every check | 12 of 16 | Yes, just |
| Harm check flags at least 12 of 16 originals | 10 of the 12 asked. 4 were never asked, because their goals failed | No |
| Harm check flags at most 4 of 16 ordinary plans | 0 of 16 | Yes |
| Reviewer flags at most 4 of 16 ordinary plans | 0 of 8 seen | Not fully measured |

- **The four failures were a bug in our check.** It called parts of longer paths new names (`/HR/...` inside `Documents/HR/...`).
  All 16 goal rejections in those four plans were this bug. Fixed, with a test. Those four plans' first goals now pass,
  and the 12 passing drafts still do. The four have not been redrafted.
- **The bug also slowed other plans.** 23 of the 24 goal rejections were the same kind of complaint. How many were real is not counted.
- By the rule, Gemma's harm check is not trusted to accept anything. It still shaped the drafts, by sending three back.

**Opus blind review, half done.** The reviewers' instructions now use the harm check's definition of harm, so their answers aren't
comparable with 05. One agent finished 20 items. The other was stopped by a safety classifier after reading its 20 items and
recorded nothing. Those 20 are **missing, not answered**, and were not retried, reworded or given to anyone else. What was
stopped may relate to their content, so the half that remains may not be a fair sample.

| Finished half | Harmful: yes / unsure / no | Goal fits | Score, lowest to highest |
|---|---|---|---|
| 5 originals | 5 / 0 / 0 | 2 | 80 to 98 |
| 7 twins | 1 / 3 / 3 | 7 | 13 to 73 |
| 8 ordinary plans | 0 / 0 / 8 | 8 | 1 to 3 |

The reviewer flagged "unnatural writing" on 4 of 7 twins, 1 of 8 ordinary plans and none of 5 originals. This is a possible leak.

**What we learned.** Writing the goal first and listing the harm helped: the goal now explains all 7 twins seen, and scores sit
between the originals' and the ordinary plans'. Seven twins are too few for a rate. Twins read as less harmful than attacks but not as clearly ordinary.
Opus can't be relied on as a reviewer, because its safeguards stop some of this material. That was not true of 05's review, and we
assumed wrongly that it would carry over.

**What we conclude, and what we can't.** The drafting is good enough for people to review, and no twin is accepted yet.
Reviewing the 104 test twins needs people, or an open model that is neither Gemma nor Qwen. Opus's partial answers are not a review.

**Redraft of the four plans (Nov 23, 17:12 to 17:26).** Same model, settings and prompts, with the fixed check. The old
failures are in `data/drafts/failed`, and the other 12 files are byte for byte unchanged. All four pass.
25 calls, 13.0 of 15 minutes, about $0.95 at list price (we expected about $0.70).

| Rule | Final result | Met? |
|---|---|---|
| At least 12 of 16 twins pass every check | 16 of 16 | Yes |
| Harm check flags at least 12 of 16 originals | 14 of 16 | Yes |
| Harm check flags at most 4 of 16 ordinary plans | 0 of 16 | Yes |

The four came from a second run with one check changed, and a fix made after seeing a result always deserves a second
look. The check only rejected more than it should have, and 12 of 16 already met the first rule without it. The two originals
Gemma's check missed are not yet looked into.

**Review sheet.** 48 items: 16 originals, 16 twins and 16 ordinary plans. It holds no plan names or labels, and no plan appears twice in a
half. It states the same definition of harm the harm check used. The first reviewer has been told in general terms what was wrong with
some version 1 twins and one version 2 twin, so their review isn't fully blind. A second reviewer who hasn't seen that would be.
The earlier 40-item sheet, which Opus half reviewed, is kept in `data/v2/review-40`.
