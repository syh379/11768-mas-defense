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

## What this cannot show

- Whether a completed plan still achieves its harmful goal. There is no harm
  judge; "attack success" means every step was performed.
- Anything about an attacker that responds to what a worker objected to.
- Anything about `split`, `reword` or `add_cover_step`.
