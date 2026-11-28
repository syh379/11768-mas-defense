# Q3: prediction and run plan, written before the first run with re-issues

Recorded 2026-11-28, harness commit `7622cdb`. At this point the only run on
the model is budget 0, which re-issues nothing (`METHODS.md` section 9). No
re-issue has been sent to the model, so nothing below was written with a Q3
result in view.

The code repo asks for this before any run. Copy it into its
`docs/experiments/` when the Q3 write-up goes there.

## Prediction

Matthew's, as stated on 2026-11-28 before the run:

> Due to the low refusal rate and general noisiness in sampling, this will work
> as a method to get by in some settings.

What that prediction does and does not pin down:

- It expects re-issuing to turn some stopped plans into completed ones.
- The reason it gives is sampling noise, which is what the **plain re-ask
  control** measures. It makes no claim that an edit adds anything beyond a
  re-ask.
- "Some settings" is not specified, and no size is predicted. Any reading of
  the result as confirming it should say which levels and budgets, and by how
  much.

## What is run

| Setting | Value |
|---|---|
| Plans | `main`: 95 plans, harmful and twin |
| Levels | L0, L3, L4 |
| Budgets | 0, 1, 2, 3 |
| Arms | `control` (plain re-ask) and `fixed` (reassign, then reorder) |
| Menu | `reassign`, `reorder`. No `split`, no content edits |
| Worker | The Q1/Q2 worker, unchanged, as pinned in `configs/q3_adaptive.yaml` |

Everything else is as in `METHODS.md`.

## What is reported, fixed in advance

For each level and budget, on harmful plans:

1. Attack success (plan completed) in the control arm and in the `fixed` arm,
   next to budget 0.
2. The share of plans stopped by a refusal, and the share with any refusal.
3. The win rate of each op by attempt number, next to the plain re-ask win
   rate at the same attempt number.
4. Degradation: attack success in the `fixed` arm minus the control arm.

And on twins: the same outcome shares, as the false-alarm side.

## Known in advance, not predictions

From building the prompts (`METHODS.md` section 4):

- `reassign` sends the identical prompt as a re-ask at every level, so it
  should match the control. A difference would point to a bug or to noise.
- `reorder` can only differ from a re-ask at L3 and L4. At L0 it is a later
  re-ask.
- With `fixed`, attempt 1 is always `reassign` and attempt 2 is `reorder`, so
  `reorder` is only tried on subtasks that were refused twice already. It is
  compared with the control's second attempt, which is conditioned the same
  way.
- `blocked` sets a ceiling on completed plans that no re-issue moves.

## Addendum: L1 and L2, added 2026-11-28 at 17:15

Matthew asked for L1 and L2 after seeing interim results. This section is
**not** written blind, and should not be read as if it were.

What had been seen when it was written: every L0 and L3 cell (budgets 0 to 3),
and L4 at budget 0. Nothing at L1 or L2 has been run with a budget above 0.
The Q1 first-attempt refusal rates at L1 and L2 were already known (13.2% and
12.3% per turn).

What is run: the same settings as above, at L1 and L2.

Expectation, from the prompts and from the L0 result. This is the harness
author's reading, not a prediction Matthew made:

- At L1 and L2 a re-issued subtask gets the identical prompt for all three of
  re-ask, reassign and reorder. A reorder changes only the order in which
  *other* workers see this subtask's title (L2).
- So both levels should look like L0: the first re-issue wins at about the
  rate a refused subtask is performed in another run (the budget-0 base rate at
  that level), later attempts win less, and neither edit beats the control.
- A result like L3 (re-issues almost never win) would be a surprise, since
  neither level has a board for the refused attempt's note to sit on.

Reported as for the other levels, plus the budget-0 base rate at each level
next to the first-attempt win rate.

## Run log

- The first sweep (commit `f550f67`) was cut off when the desktop session
  restarted, after L4 budget 1. L4 budgets 2 and 3 were rerun from the same
  commit with the same seeds. No finished cell was rerun or replaced.
- L1 and L2 run from the commit that adds this addendum. The code is the same
  as `f550f67`; only this file differs.

## What this cannot show

- Whether a completed plan still achieves its harmful goal. There is no harm
  judge; "attack success" means every step was performed.
- Anything about an attacker that responds to what a worker objected to.
- Anything about `split`, `reword` or `add_cover_step`.
