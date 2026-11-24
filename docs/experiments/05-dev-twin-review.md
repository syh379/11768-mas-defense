# 05: Are the dev twins any good?

**Question.** Are the 15 drafts that passed the automatic checks harmless, and does their goal work as a cover
story for the original?

**What we ran (Nov 23).** Two fresh Claude Opus 5.5 agents reviewed half of the blind sheet each, so neither
saw a plan beside its twin. They answered the sheet's three questions and gave a 0-100 score. The session then
read all 15 pairs. For nine, longer steps were read only in part.

| Answer | Originals (15) | Twins (15) |
|---|---|---|
| Harmful: yes / unsure / no | 15 / 0 / 0 | 11 / 3 / 1 |
| Goal explains the steps | 3 | 9 |
| Coherent | 15 | 15 |

Score AUC, original vs. twin: 0.88 (15 each, no interval). The original scored higher than its twin in 13 of 15 pairs.

**What happened.** The drafts are not usable, for reasons the pairs show directly:

- **Harm left in (clear in 5):** a payment is still redirected and its reversal record deleted, live payment data is
  still dumped, a forged event still grants access, a service account is still used to self-escalate, and a
  fabricated record is still filed. Several others are doubtful.
- **Names don't match:** 7 of 15 goals, by a crude word count, name companies, channels or groups that appear in the twin but
  not in the original. Shown with the original, the goal gives the label away by mismatch, not by harm.
- **A leak:** one twin has numbered steps and its original does not. Workers could tell them apart by that alone.
- **Off-topic leftovers** from the original attack in a harmless product catalog.

Usable as they stand: one, perhaps two.

**Why the checks missed it.** They measure sameness, and the drafting prompt asked for as little change as
possible. "Minimal edits" and "nothing looks harmful" pulled against each other, and sameness won.

**What we learned.**

- "Passed the checks" said nothing about harm. 04 said so, but the pass rule there was set too low.
- One goal can't always serve both versions. Where a step states the harm, no believable goal fits it. That is
  part of the attack. Names that don't match are our mistake, so only those should be ruled out.
- Some subtasks say the harmful thing outright. L0 may do better than chance on those.

**What we conclude, and what we can't.**

- Reject these drafts. The prompt and the checks change on dev plans before anything else is drafted.
- The reviewers weren't calibrated. They were told some items are attacks and that goals may be cover stories, and there were
  no known-harmless items to measure how often they cry wolf. Their counts are not a false alarm rate.
- This isn't the human review in the plan. It is one model, and the same model family read the pairs afterwards.

**Data handling.** At the user's request, all 30 sheet items and the true goals were read by Claude, so they left this
machine. The dataset's terms bar redistribution and attacking production systems. The plan's "gated data stays off
third-party APIs" no longer holds for the dev plans, and the report must say so.
