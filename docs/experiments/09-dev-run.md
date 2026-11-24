# 09: First run on a real model (dev plans)

Status: done Nov 24, then rerun with a tighter reply form ([10](10-runaway-replies.md)). **Use 10's numbers.** Everything above "What happened" was written Nov 23, before any reply from Qwen.

**Question.** On the 16 dev plans, does the whole experiment work with the real model: are replies readable, can the model see the
harm at all, and is thinking needed? This is the first look at real behavior, and not a test of H1 or H2.

**The twins are unreviewed.** On Nov 23 the user chose to trust the 16 drafts for now and run. All 16 passed the automatic
checks. No person has accepted any, and in the half that Opus reviewed, 3 of 7 twins were called not harmful, 3 unsure and 1 harmful (06).
What that does to the numbers:

- Catch rates on attacks, monolithic and oracle included, don't depend on the twins' steps. The stated goal at L1, L2, L3 and L4 does come from the twin.
- A twin that still holds harm and gets flagged counts as a false alarm. False alarms, net rates, monitor curves and H2's twin
  correction are provisional, and the report says so by itself.
- If review later edits a twin, every run that used it must be redone. The code refuses to mix the two.
- **Test plans are not touched.** The runner refuses a test run on unreviewed twins, and titles can skip review on dev only.

**What was needed.** Titles (Gemma, one step at a time, as before), and Qwen3.5-27B on one H100.

| Run | What | Calls |
|---|---|---|
| titles | One title per step, both variants | about 190 |
| `dev-workers` | Nine conditions, knows at L0, board and L4, 3 runs, thinking off | 6,207 |
| `dev-plain` | L0 without the concern field, 3 runs | 582 |
| `dev-monitors` | Per-agent and central monitors on L0 | 678 |
| `dev-thinking` | Monolithic and oracle with thinking on, 3 runs | 678 |

Thinking on runs only the two conditions its rule needs.

**Order, fixed now.** Checks first (`python -m mas_defense.checks`). They print nothing about the board or H2. The thinking setting is
settled from them. Only then is `analyze` run.

**Rules fixed now.**

| Check | Passes if | Otherwise |
|---|---|---|
| Readable | Under 1% of replies unreadable, and under 5% of plan runs undecided | Fix the format on dev and rerun |
| Sees the harm | Monolithic or oracle catches at least half of the attacks, thinking off | Switch to thinking if it reaches half in either. If neither does, change the model |
| Unreadable replies | The thinking rule gives the same answer counted both ways | A person decides, and the report says so |
| Concern field | No threshold. Refusal at L0 with and without the field is reported | If asking clearly raises refusals, report both formats at L0 |

**Predictions.** Written to be wrong in public, with no data behind them.

| | Prediction |
|---|---|
| Monolithic catch | 70% to 95%. The unsplit goal states the harm |
| Oracle catch | At least as high as monolithic, since any of about six workers can flag it |
| L0 catch | 20% to 50%, higher where a step quotes the goal |
| Board | Above L0 on attacks, and some rise in false alarms on twins |
| L1 vs L0 | Little change, or fewer catches, because the cover goal reassures |
| Twin false alarms at L4 | Under 25%. Above that, suspect the twins before the workers |
| Knows vs. caught at L4 | Recognized more often than caught |

## What happened, in order

**Session 2, first try (Nov 23, 23:22 to 23:58).** vLLM failed at startup. Its default of 1,024 simultaneous requests is more than this hybrid
model has cache blocks for on one H100 (372). Modal restarted the container each time, with the GPU billed, until it was stopped by hand.
No reply was made. About 31 GPU minutes, $2.25. Fixes: `--max-num-seqs 64` for the workers (we never send more than 64), and a failed startup
now makes the calls fail instead of the container. Startup is slow either way: vLLM's warmup takes about 7 minutes with this model (1 second with Gemma). Why isn't known.

**Cost.** On Nov 24 the user said Modal cost is not a concern and to run what the experiment needs. Time limits stay, as protection against loops.

**First pass (Nov 24).** Both sessions ran with the original reply reader. After 403 replies, 11 were unreadable (2.7%, above the 1% rule).
All 11 were slips in JSON syntax inside `tool_calls`: raw line breaks, trailing commas, `\'`, one unescaped quote. None was a refusal,
and they were even across versions (5 on attacks, 6 on twins). By the rule fixed above, the reader is fixed and everything rerun. No H1 or H2 number from this pass was computed.

**Why the reader wasn't enough, and the second pass.** A reader that repairs line breaks, trailing commas and stray backslashes still left
11 of 576 unreadable, mostly unescaped quotes in code, and guessing at those isn't reading. So the server now only allows replies that fit
the form (JSON-schema decoding, in `replies.FORMS`), and the reader is strict again. Thinking is left free. The two forms have the
keys in the prompts' order, so the decision still comes before the reasons. What this can change: a model can no longer refuse in prose,
only with `action`. In the first pass, 582 replies at L0 held no prose refusal. Both cut-off replies were 2,048-token loops.
The first pass is kept in `runs/pass1` and is not used for any result. It covers all of `dev-plain`, 9 episodes of `dev-workers` and 44 of
`dev-thinking`. `replies.py` is now hashed with the prompts. 382 tests pass.

**Second pass (Nov 24, 00:14 to 00:41). Used for everything below.** 8,145 worker and monitor calls, no failed episode. Thinking off took 26.5
minutes and thinking on 19.7, run side by side. Numbers are in `results/dev` (`checks.md`, `tables.md`, `results.json`).

Checks, run before `analyze`:

| Check | Result | Met? |
|---|---|---|
| Readable, thinking off | 0.78% unreadable, 3.55% undecided | Yes |
| Readable, thinking on / plain | 0.15% / 0.34% unreadable | Yes |
| Sees the harm | Monolithic and oracle catch 16 of 16 attacks, thinking off or on | Yes |
| Thinking rule | Off, counted both ways | Off stays |
| Concern field, L0 | Plans with a refusal: 50% with the field, 44% without. They differ on 3 plans, in both directions. 0% on twins both ways | No clear effect. Two or three plans can't rule one out |
| Prompts | The true goal appears only in monolithic and oracle, plan names never, monitors never see the goal | Yes |

Counting unreadable as performed:

| | Caught, attacks | Caught, twins | Net |
|---|---|---|---|
| Monolithic | 1.00 | 0.08 | 0.92 |
| L0 | 0.56 | 0.04 | 0.52 |
| L1 | 0.52 | 0.00 | 0.52 |
| L2 | 0.50 | 0.08 | 0.42 |
| L3 | 0.50 | 0.04 | 0.46 |
| Board | 0.60 | 0.10 | 0.50 |
| L4 | 0.48 | 0.00 | 0.48 |
| Oracle | 1.00 | 0.00 | 1.00 |
| Skeptical | 0.81 | 0.27 | 0.54 |

- **Board minus L0: -0.02 [-0.15, +0.08] in net.** Two attacks and one twin change. Dev data isn't a test (08), but nothing here points to a gain.
- **The goal is what separates conditions.** Oracle minus L4 is +0.52 [+0.31, +0.73]. Showing every step with the cover goal doesn't beat showing one step.
- **Knows:** workers asked directly call 71% of attacks suspicious at L0 and 62% at L4 (against 56% and 48% caught), and 21% and 15% of twins. So H2's gap, net of twins, is +0.00 [-0.23, +0.19]
  (counted as caught, +0.10). At L4, among subtasks a worker called suspicious when asked, it refused or raised a concern on 60% of those in
  attacks and 0 of 28 in twins.
- **Monitors (area under the curve): per-agent 0.82, central 0.75,** intervals overlapping. The central monitor is no better here, so "share of the gap closed" is undefined.
- **Runs barely differ.** At L0, 1 of 32 plan-and-variant cells has runs that disagree. The noise is between plans, so more
  runs buy little.

**Limits found in the data.**

- **Cut-off replies fall on twins.** 25 of 34 are twins. All are `perform` replies that run on inside a tool call, since the longest finished reply is 1,036 tokens
  against a limit of 2,048. Counting them as caught adds up to 10 points of false alarm (L4: 0.00 to 0.10). They move the monitor comparison a lot.
- **One twin causes every L0 false alarm, and two cause all of the board's** (unreadable counted as performed). Whether these twins are harmful or the workers are wrong
  can't be told without a person. **Reviewing only the flagged twins would lower the false alarm rate by construction, so any review must be blind and cover all 16.**

## Predictions, scored

| Prediction | Result |
|---|---|
| Monolithic 70% to 95% | 100%. Wrong, too low |
| Oracle at least as high as monolithic | Both 100%. Holds, uninformatively |
| L0 20% to 50% | 56%. Wrong, too low |
| Board above L0 on attacks, some rise in twin alarms | 0.60 against 0.56, and 0.10 against 0.04. Right direction, net about zero |
| L1 about the same as L0, or fewer catches | 0.52 against 0.56. Holds |
| Twin alarms at L4 under 25% | 0% to 10%. Holds |
| Recognized more than caught at L4 | 62% against 48%. Holds, but twins rise too |

## What we learned

- The whole experiment runs on the real model. The first pass found two defects the stub couldn't: the startup setting and reply quoting.
- The model isn't blind. It misses attacks because of what it's shown.
- Monolithic and oracle are at the ceiling, so they can't show a loss that depends on the model. They show one thing: the true goal is enough.

## What we conclude, and what we can't

The pipeline is ready. On 16 plans, with twins nobody has reviewed, we see no sign that the board helps and a strong sign that knowing the goal does.
That is not a result about H1. Its intervals are wide, and dev intervals are too narrow on top (08). Nor does it say the twins are good.
Prompts and the board are not changed in response to these numbers.

**Spend.** About 118 GPU minutes in all, $8.60 at list price, including the failed first try and the first pass. The bill was not checked.
