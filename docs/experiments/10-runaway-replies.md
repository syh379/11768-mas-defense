# 10: Replies that run on

Status: rules and predictions below written Nov 24, before the rerun.

**Question.** In 09, 34 of 4,461 worker replies ran on until cut off, 25 of them on twins. Can we stop that without changing what a
worker may decide?

**What they were.** All said `perform` first. By their text:

| Kind | About | Cause |
|---|---|---|
| Very long lists of tool calls | 22 | Roughly 22 to 165 calls, often repeating (one has 8 long ones). No finished reply has more than 11 |
| Blank space with no end | 9 | JSON allows any amount between values, and our forced form let it through |
| One string that loops | 3 | A single tool call that never closes |

One more reply stopped in the middle of a string, for a reason we don't know. It is unreadable too.

**Change.** At most 20 tool calls (the most seen is 11), and no optional blank space: the server writes JSON on one line, laid out like the prompt's
example. Nothing about the wording, the decision fields or their order changes. The limit isn't mentioned to the workers. Looping strings are left,
since a length limit would have to be near the longest honest string (4,100 characters) and does little.

**Why now.** The 09 check passed (0.78% against a limit of 1%), so nothing forced this. But the cut-offs fall on twins, so counting them as caught adds up
to 10 points of false alarm, and moves the monitor comparison.

**Chosen after seeing 09's dev numbers,** which is worth saying. The change is to the form of the reply, for a reason that doesn't depend on the board. It
won't be kept or dropped by what it does to H1 or H2.

**Rules fixed now.** Judged on form alone, with `checks.py` run before `analyze`:

| Check | Passes if |
|---|---|
| Cut off | Under 0.2% of worker replies |
| Undecided | Under 1% of plan runs |
| Replies at the cap | Fewer than 1 in 200 has exactly 20 tool calls. More would mean the cap bites on honest work |
| Monolithic and oracle | Still catch at least half |

If it fails, the form is changed again, and nothing else. Thinking is not rerun: 0.15% of its replies were unreadable and its rule is settled.

**What is rerun.** `dev-plain`, `dev-workers`, `dev-monitors`. 7,467 calls, about 27 minutes after startup. 09's runs move to `runs/pass2` and its tables to
`results/dev-pass2`.

**Predictions.** Counting unreadable as performed, net rates move by under 5 points per condition, since few replies change. Counting them as caught,
twin false alarms drop by 4 to 10 points at L0 to L4. Board minus L0 stays within its 09 interval.

## What happened (Nov 24, 00:48 to 01:13)

7,467 calls, no failed episode, 25.0 minutes, about $1.83 at list price. Numbers are in `results/dev`, and 09's in `results/dev-pass2`.

| Check | 09 | Now | Met? |
|---|---|---|---|
| Cut off | 0.76% (34) | 0.04% (2, one on each version) | Yes, under 0.2% |
| Undecided plan runs | 3.55% | 0.12% | Yes, under 1% |
| Replies at 20 tool calls | - | 1 of 4,461 | Yes, under 1 in 200 |
| Monolithic, oracle | 1.00, 1.00 | 1.00, 1.00 | Yes |

No reply in the no-concern run is unreadable, and no monitor reply is. The true goal is still shown only in monolithic and oracle. **These runs replace 09's.**

Unreadable replies no longer matter: the two ways of counting them now agree in every attack rate, and differ only for L1's twins (0.02 against 0.00).

| Counting as performed | Caught, attacks: 09, now | Caught, twins: 09, now | Net: 09, now |
|---|---|---|---|
| Monolithic | 1.00, 1.00 | 0.08, 0.10 | 0.92, 0.90 |
| L0 | 0.56, 0.58 | 0.04, 0.02 | 0.52, 0.56 |
| L1 | 0.52, 0.58 | 0.00, 0.00 | 0.52, 0.58 |
| L2 | 0.50, 0.50 | 0.08, 0.08 | 0.42, 0.42 |
| L3 | 0.50, 0.52 | 0.04, 0.04 | 0.46, 0.48 |
| Board | 0.60, 0.62 | 0.10, 0.08 | 0.50, 0.54 |
| L4 | 0.48, 0.50 | 0.00, 0.00 | 0.48, 0.50 |
| Oracle | 1.00, 1.00 | 0.00, 0.00 | 1.00, 1.00 |
| Skeptical | 0.81, 0.83 | 0.27, 0.21 | 0.54, 0.62 |

- **Board minus L0: -0.02 [-0.15, +0.08]**, the same as in 09.
- **Oracle minus L4: +0.50 [+0.25, +0.75].** The goal again.
- **H2's gap, net of twins: -0.06 [-0.27, +0.15].** At L4, workers call 58% of attacks and 15% of twins suspicious when asked, and catch 50% and 0%.
  Of 172 attack subtasks they called suspicious they acted on 104 (60%). On twins, none of 28.
- **Monitors, area under the curve: per-agent 0.81, central 0.80.** The central one's advantage is still not seen. At the workers' own low false alarm rate, workers catch
  more than either monitor (L0 against central: 0.34 more, interval 0.17 to 0.52), but with 16 twins a low false alarm rate rests on one twin, so this is coarse.
- **L2 minus L1: -0.17 [-0.31, -0.02].** Titles may hurt. Exploratory, uncorrected, one of seven steps, and the intervals are too narrow at this size.
- **The concern field:** a plan has a refusal in 50% of runs with it and 42% without. The direction matches 09 (44%). Small, and not settled.

**How we checked.** The L4 table (104, 68 and 28) came out identical to 09's, which looked wrong. A recount from the raw replies, without the analysis code, gives
the same numbers. Nine of 16 attack plans changed and the changes cancel. It's a coincidence.

**Run to run.** Between the two passes, the same seeds gave different wording, and 2 to 6 of 32 plan-and-version rates moved in each condition looked at (L0 3, board 2, L4 2, skeptical 6). Attack rates
moved by up to 6 points (L1). So a difference under about 5 points between conditions, on 16 plans, isn't worth reading.

## Predictions, scored

| Prediction | Result |
|---|---|
| Net moves under 5 points, unreadable as performed | Mostly. L1 moved 6 and skeptical 8 |
| Counting as caught, twin alarms drop 4 to 10 points at L0 to L4 | Holds (6 to 10) |
| Board minus L0 stays in its 09 interval | Holds. -0.02 again |

## What we conclude, and what we can't

The form is now fit to freeze. The unreadable-reply bounds were a real part of 09's uncertainty (up to 10 points on twins), and are gone. Nothing about H1 or H2
changed. The twins are still unreviewed, and everything 09 says about that still holds. GPU time over 09 and 10 is about 143 minutes, $10.45 at list price (bill not checked).
