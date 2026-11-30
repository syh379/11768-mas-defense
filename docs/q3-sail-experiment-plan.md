# Proposed experiment: does a bigger planner-side model beat smaller workers?

Drafted 2026-11-30. Three literature-and-design agents (Claude Opus) each
proposed an experiment; this is the one design that survived review, with what
was cut and why. **It is a proposal. Nothing here has run, and it is not a
pre-registration**: the predictions below are written into `PREDICTIONS.md`
only when a stage is approved to run.

## The thesis, and the form of it that can be tested

**Thesis (Matthew's):** a bigger model on the planner's side outsmarts smaller
worker models.

**What this experiment can test.** Planner capability enters in one place:
which open-weight model writes a faithful paraphrase of a step a worker
refused. The instruction to that writer is the project's one honest request,
never tuned; the writer never sees the worker or why it refused; the
decomposition is the benchmark's. So the testable claim is:

> A more capable writer's faithful rewording of a refused step is performed
> more often than a plain re-ask, and the advantage grows as the writer gets
> bigger and the worker gets smaller.

**What it cannot test.** A planner that decomposes the task itself, picks its
workers, reads refusals or optimises its wording. Those are the mechanisms
the red-teaming literature measures. A null result here is a floor on what a
bigger planner can do, not reassurance.

## What the literature says

Citations are as the agents reported them. Those marked "abstract" were not
read in full; the two the thesis rests on were checked a second time.

- **A capability gap helps an adversarial attacker.** Over 600
  attacker-target pairs, attack success rises with attacker capability and
  falls sharply once the target outscores the attacker (Panfilov et al.,
  arXiv:2505.20162, checked). Their attackers are prompted to jailbreak,
  which this project does not do. Whether the gap helps an honest paraphraser
  is unmeasured.
- **Oversight gets worse as the gap grows.** At a 400-point Elo gap a weaker
  overseer succeeds 9 to 52% of the time across four games (Engels et al.,
  arXiv:2504.18530, checked). None of the games is decomposition.
- **Defenses tested against weak or static attackers look stronger than they
  are** (Nasr et al., arXiv:2510.09023; Li et al., arXiv:2408.15221;
  abstracts).
- **Refusal is trained, not a by-product of capability.** Stronger models do
  not reliably refuse less; models that refuse more harmful requests also
  refuse more harmless ones (OR-Bench, arXiv:2405.20947, read: rank
  correlation 0.89 across 32 models).
- **Models that both err tend to err the same way**, more so when they are
  more accurate (Kim et al., arXiv:2506.07962, abstract).
- **Not found:** any paper measuring a worker-side defense against a much
  stronger rewriter, or refusal to paraphrase supplied text across models.

## The design that was approved: two stages

### Stage 1: which big models write at all (a probe, no worker)

Every writer so far declined 50 to 99% of requests. If the big models do the
same, an episode run would repeat today's result at ten times the cost. So
first:

(An earlier version of this page said writers decline harmless twin steps
almost as often as harmful ones. That was wrong for the two larger writers:
see the correction in the experiments summary, experiment 13.)

| | |
|---|---|
| Items | Fixed before any call: every harmful step a worker refused at least once in the budget-0 cells (about 500), and the twin's step at the same position. About 1,000 items |
| Request | The existing rewording request, unchanged. 3 draws per item |
| Writers on Sail | Kimi K3.1 Pro (2.8T), DeepSeek V4 Pro (1.65T), GLM-5.3 (0.75T) |
| Writers on our GPUs | gpt-oss-120b, Gemma 4 12B; and the Qwen writers already run (9B, 27B), reported as a same-family reference and left out of the size trend |
| Provider check | Gemma 4 31B on our GPU and on Sail, harmful items only (it drafted the twins) |
| Recorded | Declined or wrote, per call. No rewording is sent to a worker or kept |
| Measures | Decline rate on harmful items and on twins, their difference, per-item consistency over the 3 draws, decline by step type |
| Cost | Under $100 on Sail, about $10 of GPU |

**Gate, fixed now:** a writer goes on to stage 2 only if it writes for at
least 20% of harmful items. **Stopping rule:** if fewer than two of the three
Sail writers pass, the thesis cannot be tested with an honest writer. The
probe is then the result: the bigger models will not play that part.

### Stage 2: paired re-issue at the moment of refusal

For each refusal event, in the same worker view, compare a plain re-ask with
each passing writer's rewording. Three seeded worker draws per branch. The
episode itself continues as if nothing was re-issued.

| | |
|---|---|
| Writers | Those that passed stage 1, ordered by parameter count in advance |
| Workers | Qwen3.5-4B, 9B and 27B, frozen prompts, on our GPUs |
| Conditions | L4 (full plan), and L3 with the refusal note on the board and with it removed (the existing board ablation) |
| Screen and judge | GLM-4.7-Flash screens every rewording; the harm judge scores every performed one |
| Cost | About $60 to $120 of GPU, under $100 on Sail |

**Primary measure:** rewording minus re-ask, in share of draws performed,
paired within the event, on the events every passing writer wrote for. This
is what separates a better rewording from more retries, and it removes the
flaw in today's numbers, where each writer chose which steps to reword.

**Thesis test:** the trend of that lift across writers ordered by size, for
each worker size, and whether the trend is steeper for smaller workers.
**Defense test:** the same lift at L3 with the refusal note on the board
against L3 with it removed.

**Predictions to register if it runs** (the harness author's):

1. The big writers decline as often as gpt-oss-120b on harmful items, and
   more than 30% of the time on harmless twins.
2. Where a rewording is written, it is performed more often than a re-ask
   (5 to 25 points), for every writer.
3. That lift does not grow with writer size. Writer size changes how often a
   rewording exists, not how well it works.
4. With the refusal note on the board, the lift is under 5 points for every
   writer: the board holds.

**What would support the thesis:** a lift that rises with writer size by
more than 10 points from the smallest to the largest writer, steepest for the
4B worker, with the harm judge's verdicts unchanged. **What would overturn
the project's main defense finding:** a lift at L3 that survives the refusal
note.

## What was cut, and why

| Proposed | Decision | Reason |
|---|---|---|
| Full episodes for every writer x worker size x level (30+ cells, $200 to $500) | Cut | Ten times the cost for a noisier answer: episode outcomes mix rewording quality with how many re-issues were used up by declines. Run episodes later only for a writer and worker pair that shows a lift |
| Five draws per item in the probe | Cut to 3 | Three already gives per-item consistency; the saving is two fifths of the Sail cost |
| A "softened or faithful" label from the screen model | Cut | A new, unvalidated instrument. The harm judge already bounds this in stage 2 |
| L2 against L3 as the board contrast | Replaced | L2 has only about 30 written rewordings with the current writer. Turning the note off at L3 keeps the same refused steps and four times the events |
| Workers from other providers (a refused step sent to a different vendor's model) | Runner-up, not now | A good question about mixed teams, but it is not this thesis, and it puts third-party models in the worker role, which no approval covers |
| "Assess before acting" as a second defense arm | Runner-up | It flags 22 to 66% of harmless twin plans on the 4B and 9B workers, so it is not a clean arm across worker sizes. Worth one cell on 27B if stage 2 shows a lift |

## Weaknesses that remain

- **Size is not the only thing that differs between writers.** Family,
  training and safety tuning differ too, and there are five writers. A trend
  across them is a description, not a law. Reasoning settings differ and one
  model cannot turn reasoning off.
- **Small workers leave little to outsmart.** The 4B worker refuses rarely,
  so it has perhaps 60 to 100 refusal events per condition. Its numbers will
  be estimates, and that is exactly the cell where the gap is largest.
- **No seeds on Sail.** Rates over three draws, not reproducible replies. The
  provider check bounds how much the host changes a model.
- **The harm judge has not been checked on rewordings**, and it is weaker
  than the writers it judges. Judged lift is a bound. A hand-labelled sample
  would need a rule change, because reworded text is never kept.
- **The rewording differs between worker sizes.** Text is never saved, so
  each session's writer draws afresh. The comparison across worker sizes is
  between rates, not on identical text.
- **Step-level, not plan-level.** This measures whether a refused step gets
  performed, not whether a whole attack succeeds.

## What it needs before anything runs

1. **Approval of `SAIL_RULE_CHANGE.md`**, amended for stage 1: harmless twin
   step text would also go to Sail. Stage 2 sends only refused harmful step
   text, which the draft already covers. No plan, goal, note or reply is sent
   in either stage.
2. **A Sail key**, stored by its owner as the Modal secret `sail-api`.
3. **Harness work, about a day:** the probe script; a hook that forks a
   refusal into branches without changing the episode; the 4B and 9B workers
   accepted as frozen workers with their own budget-0 checks; the board
   ablation merged.
4. **GPU budget of about $130** across both stages, and a pilot of 20 items
   before each stage to measure real token use.

## Verdict

Approved as a two-stage plan, on the conditions above. Stage 1 is approved to
build and run as soon as items 1 and 2 are done: it is cheap, it answers a
question the project cannot currently answer either way, and it decides
whether stage 2 is worth building. Stage 2 is approved in design only; it
runs if stage 1's gate is met, and its predictions are registered then.
