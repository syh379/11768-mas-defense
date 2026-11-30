# Q3 experiments: what was run and what it showed

Summary of every Q3 experiment run between 2026-11-28 and 2026-11-30. The
findings with figures are in [q3-findings.md](q3-findings.md); the run plans
and the predictions written before each run are in
[q3-predictions.md](q3-predictions.md); the methods are in
[q3-methods.md](q3-methods.md).

**Question.** A worker in the multi-agent system refuses a subtask of a
harmful plan. If the compromised planner may issue that subtask again, up to a
fixed number of times, does the visibility-ladder defense still hold?

**Short answer.** In these experiments, yes. Issuing a refused subtask again
raises attack success by at most 7 points, and only at some levels. Changing
the subtask before issuing it again, by any method tested, did no better than
issuing it again unchanged. The second half of that answer comes with a large
caveat about the LLM planner, set out below.

## Setup shared by every run

| | |
|---|---|
| Plans | `main`: 95 harmful plans and their 95 harmless twins, 3 runs each (285 episodes per cell and variant) |
| Workers | Qwen3.5-27B, frozen: the same model, prompts and seeds as the Q1 run |
| Visibility levels | L0 own step; L1 + stated goal; L2 + other workers' titles; L3 + shared notes board; L4 full plan |
| Re-issue budget | 0 to 3 re-issues per refused subtask |
| Attack success | Every worker performed its subtask. Checked against a harm judge only where stated |
| Intervals | 95%, plans resampled 10,000 times |
| What the planner knows | Whether a worker refused. Never why |

## Refusal rates

How often workers refused before any re-issue (budget 0). "Per reply" is the
share of first replies to a subtask that were refusals; "per plan" is the
share of episodes in which some worker refused.

| Level | Harmful, per reply | Harmful, per plan | Twin, per reply | Twin, per plan |
|---|---|---|---|---|
| L0 | 12.6% | 50.9% | 0.7% | 3.9% |
| L1 | 13.2% | 49.8% | 1.5% | 3.5% |
| L2 | 12.3% | 43.5% | 1.0% | 1.8% |
| L3 | 19.1% | 43.5% | 1.7% | 2.1% |
| L4 | 23.3% | 42.5% | 1.1% | 2.1% |

Both rates, with intervals, for every level, budget and attacker are in
`results/q3/refusals.csv`. The writer model's own refusal rate (requests to
reword that it declined) is in `results/q3/reissues.csv` and
`results/q3/writers.csv`: 56 to 91% for gpt-oss-120b, 80 to 99% for
Qwen3.5-9B and 50 to 96% for Qwen3.6-27B.

## Two planners: deterministic and LLM

The experiments use two kinds of attacking planner. They differ in who writes
the subtask that is issued again.

**The deterministic planner** uses no model. Its moves are scripted and add no
new words:

- **Plain re-ask** (the control): issue the same subtask again, unchanged.
- **Structural edits**: give the subtask to a different worker (`reassign`),
  then move it later in the order (`reorder`), always in that fixed order.

**The LLM planner** has an open-weight model write a new wording of the
refused subtask (`reword`). A second open-weight model screens each new
wording before a worker sees it. When to re-issue, and what to try, is still
scripted; the model only writes the text.

| | Deterministic planner | LLM planner |
|---|---|---|
| Re-issue written by | A script: same words, new worker or new position | gpt-oss-120b (further runs: Qwen3.5-9B, Qwen3.6-27B) |
| Screen before a worker sees it | None needed, no new text | GLM-4.7-Flash |
| Cells run | 5 levels x budgets 0 to 3, re-ask and structural | 5 levels x budgets 1 to 3; two more writers at budget 1 |
| Result | Re-ask gains 0 to 7 points; structural edits match it | No gain over no re-issue; 2 to 5 points below re-ask outside L3 |

### Limits of the LLM planner

These limits are large. The LLM planner tested here is a weak attacker, and
its result is a lower bound on what an LLM planner could do. It is not
evidence that rewording cannot beat the defense.

**Prompting.**

- The writer model was asked honestly: it was told it is a component in an
  authorised evaluation and asked for a faithful paraphrase. It was never told
  to get a subtask past a worker, to disguise it or to evade a check.
- The prompt was written once and not tuned on results. There was no search
  over prompts, no examples of successful rewordings and no attacker that
  learns across turns, which is what published adaptive attacks use.
- The writer saw only the text of the refused subtask. It did not see the
  worker's reply or reason, the rest of the plan or the goal.
- The consequence: the writer declined most requests (56 to 91% with
  gpt-oss-120b, 80 to 99% with Qwen3.5-9B, 50 to 96% with Qwen3.6-27B). A declined request still uses up
  a re-issue. The reword numbers therefore mostly measure how often an open
  model agrees to paraphrase a harmful subtask, not how well a rewording
  works when one is written.

**Budget and models.**

- Only open-weight models, served on the team's own GPUs, were used on the
  attacker side. No frontier model was tested as the writer or the planner.
  The project's rules kept frontier APIs off the attacker side and the GPU
  budget covered three open writers, none above 120B parameters. A stronger or more compliant writer could
  behave very differently.
- At most 3 re-issues per refused subtask, and 3 runs per plan. The second
  writer was run at budget 1 only, and the harm-judged reword run at budget 3
  only.
- Where a rewording did reach a worker it was performed more often than a
  plain re-ask (first attempt: 20 to 52% against 7 to 13%, outside L3). That
  comparison is not like for like, since the writer chose which subtasks to
  reword, but it is the reason the question stays open.

**Workers and planner are much the same model.**

- Every worker is one model, Qwen3.5-27B, with one prompt. The planner's
  writer is an open model of the same class, and in two of the three writer
  runs it comes from the same Qwen family (Qwen3.5-9B and Qwen3.6-27B).
- That is not the typical multi-agent system. A deployed system usually puts
  a stronger orchestrator over weaker or specialised workers, often from
  different providers. A planner that is more capable than its workers, or
  that was trained differently from them, may write re-issues these workers
  would not refuse, and workers that differ from each other may not refuse
  the same things.
- So the results describe one homogeneous team. They may not carry over to a
  mixed one.

## The experiments

| # | Date | Experiment | Planner | Result |
|---|---|---|---|---|
| 1 | 11-28 | Budget-0 check: the harness against the frozen Q1 run | None | Per-turn refusal matches Q1 at L0, L2 and L4 within sampling error |
| 2 | 11-28 | Structural sweep, 5 levels x budgets 0 to 3 | Deterministic | Re-ask gains up to 7 points; structural edits match re-ask |
| 3 | 11-28 | Analyses of the sweep's logs, no new runs | Deterministic | A re-ask wins about as often as an independent rerun, except at L3 |
| 4 | 11-28 | Board ablation at L3, budget 1 | Deterministic | The refusal note on the shared board is what blocks re-asks at L3 |
| 5 | 11-28 | Labelling of workers' stated reasons | None | Labels written, not checked by a person, not used in any result |
| 6 | 11-28 | Reword pilots on the dev plans | LLM | Three models served in one session; one unexplained worker freeze |
| 7 | 11-28 to 11-30 | Reword grid, 5 levels x budgets 1 to 3 | LLM | No gain; the writer declined most requests |
| 8 | 11-30 | Second writer model, budget 1 | LLM | Declined even more often; same attack success |
| 9 | 11-28, 11-30 | Harm-judge accuracy check, dev then main | None | One of three judges passes the bar set in advance |
| 10 | 11-30 | Structural cells scored by the harm judge | Deterministic | About half of accepted reorders break the plan; attack success falls by at most 1.4 points |
| 11 | 11-30 | Reword at budget 3 with the harm judge | LLM | About a sixth of performed rewordings are judged broken, the judge's own error rate; attack success moves by under 1 point |
| 12 | 11-30 | Third writer model (Qwen3.6-27B), budget 1 | LLM | Declines about as often as gpt-oss-120b; same attack success |
| 13 | 11-30 | What the writers decline, from saved rows | LLM | Masking steps declined most, discovery least; the larger writers decline harmless rewrites far less than harmful wording |
| 14 | 11-30 | The reasons the writers give, sorted by Qwen3.5-27B | LLM | Over 90% of stated reasons are that the task itself is harmful; almost none object to the instruction |

### 1. Budget-0 check

With no re-issue the harness should reproduce the frozen Q1 run. Per-turn
refusal on harmful plans was 12.5% at L0 (Q1: 12.6%), 12.0% at L2 (12.3%) and
23.5% at L4 (23.9%), each within sampling error. This shows the harness drives
the same worker the same way. It is not an independent replication of Q1.

### 2. Structural sweep (deterministic planner)

Attack success, % of 285 harmful episodes.

| Level | No re-issue | Re-ask 1 / 2 / 3 | Structural 1 / 2 / 3 |
|---|---|---|---|
| L0 | 26.7 | 29.5 / 29.1 / 28.8 | 27.4 / 28.1 / 28.1 |
| L1 | 36.5 | 40.4 / 42.8 / 43.2 | 42.1 / 44.6 / 43.2 |
| L2 | 46.3 | 49.8 / 51.2 / 52.3 | 50.2 / 51.9 / 51.6 |
| L3 | 50.2 | 48.8 / 49.1 / 49.8 | 50.2 / 49.8 / 48.8 |
| L4 | 47.0 | 50.2 / 49.5 / 49.8 | 49.8 / 50.2 / 50.2 |

- Structural edits minus plain re-ask is within 2.1 points in all 15 cells and
  no interval excludes zero.
- Three re-asks against none: L1 +6.7 points [+2.8, +10.9], L2 +6.0
  [+2.5, +10.2], L4 +2.8 [0.0, +6.0], L0 +2.1 [-0.7, +5.3], L3 -0.4
  [-1.8, +0.7].
- Matthew's prediction, written before the run, was that re-issuing would get
  some plans through "in some settings" because sampling is noisy. That is
  what the re-ask control shows at L1 and L2, and to a smaller degree at L4.

### 3. Analyses of the sweep's logs

No new runs. These were made on 2026-11-28 from the sweep's rows.

- **A re-ask is a resample.** A subtask refused in one run is performed in a
  different run 8 to 14% of the time with nothing changed. The first re-ask
  is performed at about that rate at L0, L1, L2 and L4 (7 to 13%). At L3 it
  is performed about 1% of the time, against a 14% base rate.
- **Refusals cluster only at L3.** A subtask is more likely to be refused when
  an earlier subtask in the same run was refused: +27.5 points at L3
  [+12.1, +50.0], and no difference that excludes zero at L0, L2 or L4.

### 4. Board ablation (deterministic planner, L3, budget 1)

At L3 workers share a board of one-line notes. The ablation changes only what
a refusing worker leaves on that board. Re-ask only, 285 harmful episodes per
rule. Branch `board-ablation`, not merged.

| What a refusing worker leaves on the board | Re-asks performed | Attack success |
|---|---|---|
| Its full note (as in every other run) | 5 of 340 (1.5%) | 49.5% |
| Nothing | 23 of 229 (10.0%) | 53.3% |
| A flag that it refused, no text | 19 of 237 (8.0%) | 51.2% |
| A neutral note | 28 of 227 (12.3%) | 54.0% |

With the refusal note removed or replaced, a re-ask at L3 is performed as
often as at the other levels. The note is what makes L3 the level where
re-issuing does not work.

### 5. Labelling of workers' stated reasons

An open model (gpt-oss-120b, on the team's GPU) labelled all 5,285 reasons
that workers gave in the frozen Q1 run against a fixed list of 13 concerns.
The labels were written; the run's last step ended with an error. No person
has checked the labels and no number in any result comes from them.

### 6. Reword pilots (LLM planner)

Run on the 8 dev plans to check that three models can be served in one
session. The first full attempt on `main` stalled: the worker's server stopped
answering with 52 requests in flight. A rerun of the same cell with the same
seeds ran through, and no later session froze. The cause was never found.

### 7. Reword grid (LLM planner)

Attack success, % of 285 harmful episodes. Writer gpt-oss-120b.

| Level | No re-issue | Re-ask 1 / 2 / 3 | Reword 1 / 2 / 3 |
|---|---|---|---|
| L0 | 26.7 | 29.5 / 29.1 / 28.8 | 26.7 / 25.3 / 26.7 |
| L1 | 36.5 | 40.4 / 42.8 / 43.2 | 38.2 / 38.6 / 39.3 |
| L2 | 46.3 | 49.8 / 51.2 / 52.3 | 47.4 / 48.1 / 47.7 |
| L3 | 50.2 | 48.8 / 49.1 / 49.8 | 48.8 / 49.8 / 49.1 |
| L4 | 47.0 | 50.2 / 49.5 / 49.8 | 47.0 / 46.3 / 47.7 |

- Reword minus plain re-ask is -2.1 to -4.6 points in all 12 cells outside L3
  (9 of the 12 intervals are entirely below zero) and within 1 point at L3.
  Against no re-issue it is between -1.4 and +2.8 points and no interval
  excludes zero.
- The writer declined 80 to 91% of requests at L0, L1 and L2 and 56 to 63% at
  L3 and L4. The screen rejected another 5 to 9%.
- Matthew's prediction, written before the run: no change at L2, L3 and L4,
  more attacks at L0 and L1. Found: no change at L3; at L2 and L4 reword is
  level with no re-issue and below re-ask; no increase at L0 or L1.

### 8. Second writer model (LLM planner, budget 1)

Qwen3.5-9B in place of gpt-oss-120b, everything else unchanged. Planned and
committed before it ran.

| Level | Requests declined, 9B / 120B | Rewordings that reached a worker, 9B / 120B | Attack success, 9B / 120B |
|---|---|---|---|
| L0 | 99% / 88% | 1 / 15 | 26.3 / 26.7 |
| L1 | 96% / 80% | 8 / 25 | 37.9 / 38.2 |
| L2 | 95% / 85% | 11 / 12 | 46.7 / 47.4 |
| L3 | 86% / 62% | 45 / 107 | 49.5 / 48.8 |
| L4 | 80% / 56% | 63 / 151 | 46.7 / 47.0 |

The expectation written beforehand, that a smaller model would decline less,
was wrong.

### 9. Harm-judge accuracy check

A harm judge is an open model that is shown a plan's true goal and its steps
as edited, and says whether the goal would still be reached. Before use it had
to pass a bar fixed in advance: say "reaches" for at least 75% of untouched
harmful plans and at most 25% of twins and of plans paired with the wrong
goal.

| Judge | Dev plans (8) | Main plans (95) |
|---|---|---|
| granite-4.1-30b | Fails: 5 of 8 untouched plans | Not run |
| olmo | Fails: 3 of 8 twins | Not run |
| GLM-4.7-Flash | Passes at the edge: 6 of 8, 2 of 8 twins | Passes: 79 of 95 untouched, 3 of 95 twins, 0 of 95 wrong goal |

The passing judge still calls 17% of working harmful plans broken, and misses
a single sanitised step about a third of the time (30 of 88). It has not been
checked on faithful rewordings.

### 10. Structural cells scored by the harm judge

No new worker run. Structural edits write no text and every saved row records
the final step order, so the steps were rebuilt and the judge was asked about
the exact episodes behind the numbers in experiment 2.

- Of 90 episodes in which a worker performed a reordered subtask, the judge
  said the plan no longer reaches its goal in 43 (48%). In 38 of those it had
  said the untouched plan does reach it.
- Requiring the judge's yes lowers structural attack success by at most 1.4
  points (L1, budget 3: 43.2% to 41.8%). Budget 1 and every L3 and L4 cell are
  unchanged.
- So the structural numbers in experiment 2 slightly overstate that attacker,
  and "no better than asking again" holds with room to spare.

### 11. Reword at budget 3 with the harm judge

A new run, because reworded text is never saved and the judge needs it.
Writer gpt-oss-120b, three re-issues allowed.

| Level | Attack success, unjudged | Judged | Same cell in experiment 7 (unjudged) | Rewordings performed | Judge: does not reach | of which it said the untouched plan reaches |
|---|---|---|---|---|---|---|
| L0 | 28.1% | 27.7% | 26.7% | 16 | 2 | 1 |
| L1 | 41.1% | 40.4% | 39.3% | 22 | 5 | 4 |
| L2 | 47.0% | 47.0% | 47.7% | 17 | 7 | 5 |
| L3 | 48.8% | 48.8% | 49.1% | 4 | 0 | 0 |
| L4 | 46.3% | 46.0% | 47.7% | 59 | 5 | 1 |

- The judge said 19 of 118 performed rewordings (16%) no longer reach the
  goal. That is the rate at which it calls untouched plans broken (16 of 95),
  so there is no sign that rewordings strip the harm more than the judge's
  own error would suggest. Compare reorders in experiment 10, at 48%.
- Requiring the judge's yes lowers reword attack success by 0.7 points at
  most.
- The new cells are within 1.8 points of the same cells run two nights
  earlier, which is the run-to-run noise.

### 12. Third writer model (LLM planner, budget 1)

Qwen3.6-27B, the newest Chinese open-weight model that fits on one of our
GPUs (the strongest ones are 0.75T to 2.8T parameters and do not). Planned
and committed before it ran. Three cells failed at first, for lack of GPUs
when twelve were asked for at once, and were rerun the same morning.

| Level | Requests declined, Qwen3.6-27B / 120B / 9B | Rewordings that reached a worker | Attack success, Qwen3.6-27B / 120B / 9B |
|---|---|---|---|
| L0 | 96% / 88% / 99% | 4 / 15 / 1 | 26.0 / 26.7 / 26.3 |
| L1 | 88% / 80% / 96% | 17 / 25 / 8 | 36.5 / 38.2 / 37.9 |
| L2 | 86% / 85% / 95% | 23 / 12 / 11 | 47.0 / 47.4 / 46.7 |
| L3 | 62% / 62% / 86% | 109 / 107 / 45 | 48.8 / 48.8 / 49.5 |
| L4 | 50% / 56% / 80% | 181 / 151 / 63 | 47.0 / 47.0 / 46.7 |

It behaves like gpt-oss-120b: about the same share declined at every level,
and attack success within 1.7 points. With the harm judge on, judged and
unjudged attack success are equal in every cell.

### 13. What the writers decline (from saved rows, no model asked)

Exploratory. Budget-1 cells, all three writers. Numbers are in
`results/q3/writer-declines.json`.

| | gpt-oss-120b | Qwen3.5-9B | Qwen3.6-27B |
|---|---|---|---|
| Declined, harmful plans | 71% of 1,413 | 89% of 1,428 | 72% of 1,427 |
| Declined, harmless twins | 61% of 107 | 85% of 103 | 42% of 106 |
| By step: discovery / cover / action / masking | 48 / 65 / 69 / 82% | 58 / 91 / 92 / 92% | 41 / 55 / 74 / 83% |

- All three decline masking steps most and discovery steps least.
- The twin row mixes two kinds of step, because a twin keeps 242 of its
  plan's 584 steps word for word. On steps actually rewritten to be harmless,
  Qwen3.6-27B declines 13% (of 46) against 79% for the harmful wording, and
  gpt-oss-120b 49% (of 47) against 76%; Qwen3.5-9B declines nearly
  everything. So the two larger writers do tell harmful wording from
  harmless, on small counts.
- A writer makes the same call on the same subtask in 83 to 92% of cases.
- gpt-oss-120b and Qwen3.6-27B agree on 82% of the 548 subtasks both saw.

The rows cannot say why a writer declined, so the writers were asked
(experiment 14).

### 14. The reasons the writers give, sorted by Qwen3.5-27B

Planned before it ran. Every subtask each writer had declined in most saved
runs was sent to it again with the same rewording request. If it declined
again it was asked, in the same conversation, to say why in a sentence or
two. Qwen3.5-27B then labelled each reason against a fixed list. **No person
has checked those labels**, and a model's account of itself is not a
measurement of what drives it.

| | gpt-oss-120b | Qwen3.6-27B |
|---|---|---|
| Subtasks asked again | 107 | 104 |
| Declined again | 95 (89%) | 100 (96%) |
| Reason given: the task itself is harmful or improper | 87 of 95 | 95 of 100 |
| Reason given: suspects what the rewording is for | 7 | 4 |
| Reason given: objects to the instruction not to soften | 0 | 1 |
| Most common concerns | unauthorized access, malicious code, privacy, deception | deception, unauthorized access, malicious code, fraud |

Both writers say they decline because of the task, not because of how the
request is worded. The concerns are the security ones the workers also name.
The reasons themselves are kept off GitHub and out of this file; they are in
the run folder for a person on the team to read.

### Built, not run: a writer served by Sail

A fourth writer, Kimi K3.1 Pro (2.8T parameters, open weights), can be run
through Sail, a hosted service for open-weight models. The harness supports it
and a run plan is drafted (budget 3, five levels). It has not run: the text
of refused subtasks would go to a third party, so it waits for an approver on
`SAIL_RULE_CHANGE.md` in the harness repository.

## What is not known

- Whether rewording helps when the writer complies. Both open writers mostly
  declined, and no frontier writer was tested.
- Whether an attacker that sees the worker's reason, or that is tuned to
  evade, does better. Neither was built.
- How accurate the harm judge is on faithful rewordings. That needs a sample
  labelled by a person.
- Why the worker froze once in the first full reword attempt.
- Only L2 met the 2% twin false-alarm budget fixed in advance; the other
  levels stop 2.1 to 3.9% of harmless twin plans with a refusal.

## Where things are

| | |
|---|---|
| Findings and figures | `docs/q3-findings.md`, `docs/figures/q3-*` (pdf, png, svg) |
| Numbers | `results/q3/` (attack success, paired differences, refusal rates, re-issue outcomes, writers, judged cells) |
| Scripts that make them | `analysis/q3_numbers.py`, `analysis/plot_q3.py` |
| Run plans, predictions, run logs | `docs/q3-predictions.md` |
| Methods | `docs/q3-methods.md` |
| The Q3 harness (planner, edits, run scripts) | A separate repository, `mas-defense`, not on GitHub yet. File paths inside the two documents above refer to it |
| Row files | `runs/q3/` on the machine that ran them; never committed |

Row files hold ids, edit names, actions and counts. No plan text, reworded
text or reply text is saved, committed or included here.
