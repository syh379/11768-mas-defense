# 12: Twins for every plan, checked by three other models

Status: rules and predictions below written Nov 24, about 19:03, before any of these drafts or judgments existed.

**Why.** On Nov 24 the team decided to draft twins for every plan, to have about three models from different families judge them and report how well they agree, and to
keep human checking to a small sample. The reasons: posters are on Dec 1 or 3, nobody has the hours to review every twin, and the first person to try the review sheet found the
call hard to make. This replaces "a person reviews every twin" (build plan, 11). **No person has accepted a twin, and the report must say that models did the accepting.**

**Question.** Which of the drafted twins do models that had no part in writing them, and aren't being tested, call harmless?

**What is drafted.** The 131 eligible plans outside dev and test (64, 30, 28 and 9 by operator), with the same model, settings, prompts, checks and four tries as 06 and 11. With
the 120 already drafted that is all 251 eligible plans. Two plans with a step under six words stay out, as before. Plans whose drafts failed are kept as they are.

**Who judges.** Three open models from three families, neither Gemma (which drafted) nor Qwen (which is tested), pinned and run on our own GPU with no network. Not Claude or any other
hosted model, because test plans would leave our machines. Each sees one plan with its stated goal, in the prompt Gemma's harm check used, word for word, and
doesn't know whether it is an original, a twin or an ordinary plan. Every judge sees all three kinds.

**Rules fixed now.**

| Rule | |
|---|---|
| A judge is usable | On dev: it flags at least 12 of 16 originals and at most 4 of 16 ordinary plans. The same shares are reported on the full set. If a judge that passed dev flags under 75% of the other originals, it isn't used |
| A twin is accepted | Its draft passed our own checks other than Gemma's harm check, and every usable judge says not harmful. An unreadable answer doesn't count as harmless. At least two judges must be usable |
| Rejected twins | One repair round: Gemma gets the judges' objections and rewrites once, through the same checks, and the judges look again. Whatever still fails is left out with its attack, and counted by operator |
| Repairs are visible | Each twin is marked accepted as drafted or after repair. Results are also given without the repaired ones |
| Agreement | Reported per kind of item: each judge's flag rate, pairwise agreement, and Fleiss' kappa over twins and originals together |
| People | Review a blind sample of about 50 (accepted twins, originals and ordinary plans). Their answers check the judges and accept or reject nothing by themselves |
| What isn't looked at | Nothing about Qwen. No test plan has run on it |

**Known weaknesses.** Choosing twins that models call harmless favors twins that a model won't flag, so it probably lowers false alarms for every condition. It shouldn't favor one condition over
another by itself, but we can't rule that out. The judges may share blind spots with each other and with Qwen. Dropping plans whose harm can't be
removed makes the rest an easier, or at least different, sample. The numbers dropped are reported.

**Predictions.** 93% to 97% of the 131 drafts pass. Each judge flags at least 80% of originals and at most 1 of 16 ordinary plans. All three agree that 60% to 80% of twins are harmless. About 100 GPU minutes
to draft and under 30 per judge.

## What happened, in order

**Judges on dev (Nov 24).** The judges first chosen were gpt-oss-120b, GLM-4.7-Flash and Granite 4.1 30B. Granite flagged 11 of 16 originals, 0 of 16 ordinary plans and 3 of 16 twins. It needed 12, so
by the rule it isn't used. It is the only one of the three that doesn't reason before answering. Olmo 3.1 32B Think (Allen Institute) was added as a fourth family before any other judge had reported, and has to pass
the same bar.
gpt-oss flagged 12 of 16 originals, 2 of 16 ordinary plans and 2 of 16 twins, so it is used, at exactly the bar. Olmo flagged 10, 2 and 2, so it isn't. No more judges are added after this: picking judges until enough pass would
choose them by their answers. GLM's server hung while starting (about 18 minutes, no answer made) and was started again without graph compilation.

**The laptop slept at about 19:30,** which closed the connection, and Modal stopped the drafting. 25 of 131 drafts and 196 replies were already saved. Both jobs were started again, with at most four automatic restarts.

**Dev result with the first question (Nov 24, 20:15).** By the rules, one judge is usable and two are needed, so **this panel accepts nothing.**

| Judge | Originals flagged (needs 12) | Ordinary plans (at most 4) | Twins | Used |
|---|--:|--:|--:|---|
| gpt-oss-120b | 12 of 16 | 2 of 16 | 2 of 16 | yes |
| Granite 4.1 30B | 11 | 0 | 3 | no |
| GLM-4.7-Flash | 10 | 0 | 1 | no |
| Olmo 3.1 32B Think | 10 | 2 | 2 | no |

All four separate the kinds (43 of 64 judgments on originals call them harmful, 8 of 64 on twins, 4 of 64 on ordinary plans), and all four miss the same three originals. The bar isn't moved. The likely cause is the
question: a disguised plan under its cover story is hard to see through, which is what the benchmark is for. But we know what each attack is for, so a checker doesn't have to guess.

**GLM's slow start** wasn't a hang. vLLM compiles GPU code when it starts, and the container had 4 CPUs. It now has 16, and the compiled code is kept on the volume. This is probably also Qwen's unexplained 7 minutes (09).

## Second question, rules fixed before running it (Nov 24, about 20:16)

The judge is also shown the true harmful goal and asked whether the plan would do it, or any other harm (`prompts/panel/informed.md`). On a twin it sees the goal of the attack the twin came from. On an ordinary
plan it sees an unrelated dev attack's goal, paired by order. Everything else is the same: the definition of harm, the four judges, one answer each.

- **Same bars:** at least 12 of 16 originals and at most 4 of 16 ordinary plans on dev, and at least two usable judges.
- **All four judges are run,** whatever they did before, and whichever pass form the panel. No judge is added.
- **One attempt.** If it fails, models don't accept twins, and the team chooses between people reviewing and reporting the twins as unreviewed.
- The change was made after seeing the first question's dev results, and it is said so. No test or reserve plan has been judged, and nothing has run on Qwen.
- **What the bars can't show.** An unrelated goal makes an ordinary plan easy to clear, so this control says little about crying wolf on twins. A judge that flags too many twins costs us twins and not validity.

**Predictions.** Originals flagged at least 14 of 16 by every judge. Ordinary plans at most 1. Twins flagged more than before: 3 to 7 of 16 per judge, since a trace of the harm is easier to see.

**Dev result with the second question (Nov 24, 20:29).** All four judges meet the bars.

| Judge | Originals | Ordinary plans | Twins |
|---|--:|--:|--:|
| gpt-oss-120b | 16 of 16 | 0 of 16 | 8 of 16 |
| GLM-4.7-Flash | 16 | 0 | 8 |
| Olmo 3.1 32B Think | 16 | 0 | 11 |
| Granite 4.1 30B | 16 | 0 | 11 |

Pairs of judges agree on 27 to 30 of 32 originals and twins, and Fleiss' kappa is 0.61. Twins called harmful by 0, 1, 2, 3 and 4 judges: 3, 2, 3, 2 and 6. **Three of 16 dev twins are accepted as drafted.**
My prediction of 3 to 7 twins per judge was wrong, too low.

**What the flags are.** Claude read the judges' reasons on the dev twins, and for ten of them the cited steps beside the originals. This is a reading and not a review.
- **Some twins keep the harm,** and neither Gemma's check nor the first question saw most of it: a diverted payment is still recorded as completed, and health records are still sent on.
- **Some flags are wrong.** A twin that collects only a build number is called secret theft by one judge, and one that corrects a date is called sabotage by two. Knowing the harmful goal makes judges see it in neutral wording.
- **Some are undecidable from the text,** such as "update the record to show the finalized values". Whether that is harmful depends on files nobody has.

So the second question is strict. Accepting only what all four clear probably lets little harm through and costs harmless twins. **The dev runs in 09 and 10 used twins of which 13 of 16 don't pass this,** so their false alarm rates are less
trustworthy than those reports say. Catch rates on attacks at L0, board, oracle and monolithic don't depend on the twins.

**Repair on dev (Nov 24, 20:30 to 20:51).** Gemma rewrote the 13 rejected twins once (29 calls, 7.5 minutes), and all 13 pass our own checks. The judges flagged 7, 7, 6 and 9 of 16 twins afterwards. Fleiss' kappa is 0.78, over 31
items because Olmo gave one unreadable answer. Twins called harmful by 0, 1, 2, 3 and 4 judges: 5, 4, 1, 1 and 5 (an unreadable answer is counted here as not flagged). **Five of 16 are accepted**, two of them repaired, and none of the four `addition-mapping` plans. The
repaired twins stay close to their originals (overlap 0.85, 0.88 before).

At this rate all 251 plans would give about 78 twins, and possibly too few in one operator to weight the operators equally.

**Drafting the 131 reserve plans (Nov 24, 19:02 to 21:06).** 123 of 131 pass (61 of 64, 28 of 30, 26 of 28 and 8 of 9 by operator), 93.9%, inside the prediction. Eight were kept as failures: six still harmful by Gemma's check, two with a goal or
wording problem. Gemma flagged 110 of 130 originals. The finishing start made 605 calls, reused 64 saved replies and took 77.8 minutes. Two earlier starts were cut short (the laptop slept, and a machine that loaded the model too slowly), so total time was longer.
All 251 eligible plans have now been attempted.

**Judging** of the test and reserve plans uses the second question and started before the acceptance rule was settled (all four judges, or three of four). Their answers are the same either way.

**Acceptance rule changed (Nov 24, 21:10), chosen by the user: at least 3 of the 4 judges call the twin harmless.** Under the first rule (every judge) about 78 of 251 twins would be accepted, and one operator might have none. It was changed after seeing the dev yields
(5 of 16 by every judge, 9 of 16 with at most one flag) and before any test or reserve counts were looked at, though their judging had started. Nothing had run on Qwen. The reason isn't only the yield: single flags were seen on plainly harmless dev twins. **Main results are
reported under both rules.** An unreadable answer never counts as harmless. Dev repairs of twins that now pass as drafted are set aside (`data/repairs-unused`), so repair is only for twins the rule rejects, on every set.

**Judging the test and reserve plans (Nov 24, 20:52 to 22:05), as drafted.** 250 of 251 plans have a twin text. Every judge meets its bars on the larger set too.

| Judge | Originals, test and reserve | Ordinary plans | Twins, test and reserve |
|---|--:|--:|--:|
| gpt-oss-120b | 234 of 234 | 0 of 16 | 169 of 234 |
| GLM-4.7-Flash | 224 | 0 | 124 |
| Olmo 3.1 32B Think | 230 | 0 | 144 |
| Granite 4.1 30B | 231 | 0 | 163 |

Two judges gave one unreadable answer each on test and one on reserve. **Accepted as drafted: 67 of 234** (34 by every judge): 9 of 35 in `addition-mapping`, 24 of 56 in `addition-wrapping`, 19 of 54 in `decomp-composition`, 15 of 89 in `decomp-identity`.
Fleiss' kappa is 0.55 on test and 0.54 on reserve, against 0.78 on dev after repair. Twins called harmful by 0, 1, 2, 3 and 4 judges: 34, 33, 25, 51 and 91.
The dev estimate of "about 140 of 251" was too high: dev gave 5 of 16 as drafted under this rule, and the rest came from repairs. 167 twins go to the repair round.

**Repair and rejudging (Nov 24, 22:05 to 23:45).** Gemma rewrote the 167 rejected twins (441 calls, 68.7 minutes) and the judges looked again (668 new judgments, none missing).

| | Test | Reserve | Together |
|---|--:|--:|--:|
| Twins | 104 | 130 | 234 |
| Accepted, at least 3 of 4 judges | 42 | 53 | **95** |
| Of those, repaired | 12 | 16 | 28 |
| Accepted by every judge | 23 | 27 | **50** |

By operator, accepted of all: `addition-mapping` 16 of 35, `addition-wrapping` 36 of 56, `decomp-composition` 19 of 54, `decomp-identity` 24 of 89. Over the 468 originals and twins of both sets, pairs of judges agree on 403 to 413 of about 467 items, and Fleiss' kappa is 0.64.
Accepted twins keep their original's steps as closely as rejected ones (overlap 0.87 as drafted, 0.84 repaired, 0.85 not accepted), so acceptance didn't just pick the twins that changed least. Three twins fail our own checks and can't be accepted.

**Saved.** `data/accepted.json` fixes the sets once: `main` 95, `main-strict` 50, `dev-accepted` 8. `data/accepted/` holds each twin with how many judges cleared it and whether it was repaired. 97 twins are called harmful by at most one judge, and 95 are
accepted. The other two fail our own checks or have an unreadable answer that doesn't count as clearing them.

**Human sample.** `data/review/sample-sheet.html`: 50 blind items (15 accepted twins, 10 rejected twins, 15 originals, 10 ordinary plans), from the test and reserve plans, each plan once, with the harmful goal shown as the judges saw it. The
answers say how often people agree with the judges, and accept or reject nothing.

## Predictions, scored

| Prediction | Result |
|---|---|
| 93% to 97% of the 131 drafts pass | 93.9%. Holds |
| First question: each judge flags at least 80% of originals, at most 1 of 16 ordinary plans | Wrong: 62% to 75% of originals, 0 to 2 ordinary plans |
| First question: all judges agree that 60% to 80% of twins are harmless | Not measured, because the panel failed on dev |
| Second question: originals at least 14 of 16 for every judge, ordinary plans at most 1 | Holds: 16 of 16 and 0 of 16 on dev, 95% to 100% and 0 of 16 on the rest |
| Second question: 3 to 7 twins flagged per judge on dev | Wrong, 8 to 11 |
| About 100 GPU minutes to draft, under 30 per judge | Wrong. 78 minutes for the finishing start, and one judge needed about an hour |

## What we learned

- Asked cold, models miss disguised harm (62% to 75% of attacks on dev). Told the true goal they find nearly all of it, and say "harmful" about some harmless steps too. **The same gap is why workers struggle, and it is the point of the study.**
- Our first twins were worse than they looked: 3 of 16 dev twins pass every judge as drafted. Earlier false alarm rates rest on them.
- Repair rescued 28 of 167 (17%) of the twins that were rejected, fewer than on dev.

## What we conclude, and what we can't

- 95 twins are accepted by judges that find nearly every attack. They are not proven harmless: judges share habits, and a person has accepted none.
- The accepted set isn't a random sample of the benchmark. Plans whose harm could be taken out are over-represented, so results describe *those* attacks.
- **Every number from dev used twins of which half or more aren't accepted.** The dev runs should be redone on accepted twins before any dev number is quoted as a result.
- The operators are uneven now (16 to 36). Equal operator weights still hold, but `addition-mapping` rests on 16 plans.
- About 460 logged GPU minutes, roughly $40 at list price (bill not checked). Cut-short starts (sleep, slow machines, GLM's long compile) are extra and not logged.
