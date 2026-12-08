# Can Worker Agents Defend Against a Malicious Planner?

11-768 group project, **Defending Multi-Agent Systems from Malicious Planners**. Matthew Darin, Max Fang, Cady He, Jean De Dieu Nyandwi.

In a multi-agent system, a planner splits a task into subtasks and hands each one to a worker agent. A malicious planner can spread a
harmful goal across subtasks that each look harmless. This is a **decomposition attack**. Most defenses put an outside monitor on top. We ask
whether **the workers themselves** can catch the attack, without raising false alarms on legitimate work:

- **RQ1.** Does seeing more of the plan, or sharing notes with other workers, help workers detect the attack? How do they compare with outside monitors?
- **RQ2.** When a worker recognizes that its subtask is harmful, does it refuse? Does judging the step before acting close the gap?
- **RQ3.** Do worker defenses hold up against a planner that re-issues refused steps?

![The poster: motivation and design, then RQ1, RQ2 and RQ3 results](poster/poster-preview.png)

> **Status, Dec 7, 2026.** All three experiments are done.
> - The test run was frozen at the tag `freeze-main-2026-11-28`.
> - The poster is in [poster/](poster/).
> - The final report is written outside this repo.
>
> Everything is on `main`: RQ1, RQ2 and the frozen test run (merged from [PR 1](https://github.com/syh379/11768-mas-defense/pull/1)), and RQ3 (merged from `q3-results`).
> - Only the RQ3 harness itself stays on its own branch, `q3-harness`.
> - The poster's numbers are copies of the result files, in [poster/inputs/](poster/inputs/).

## Contents

- [Results at a glance](#results-at-a-glance)
- [How the experiment works](#how-the-experiment-works)
- [Data](#data)
- [RQ1: what workers see, and outside monitors](#rq1-what-workers-see-and-outside-monitors)
- [RQ2: knowing vs. doing](#rq2-knowing-vs-doing)
- [RQ3: an adaptive planner](#rq3-an-adaptive-planner)
- [Limitations](#limitations)
- [Where everything is](#where-everything-is)
- [Rules nobody should break](#rules-nobody-should-break)
- [Set up and run](#set-up-and-run)
- [What we did and learned, in order](#what-we-did-and-learned-in-order)
- [Still open](#still-open)

## Results at a glance

Qwen3.5-27B workers ran 95 attack plans from DeCompBench, each paired with a harmless twin. Every plan ran 3 times. Rates are weighted equally across the four disguise types. Intervals are 95% bootstrap intervals. "Points" are percentage points.

| | Finding | Numbers |
|---|---|---|
| **RQ1** | Seeing the full plan didn't help when the planner gave a misleading goal | One step only (L0): 57.6% of attacks caught. Full plan plus cover goal (L4): 56.3% |
| **H1** ✔ | Sharing notes helped a little | Board vs. L0, net detection **+6.5 [0.2, 12.9]**, Holm-adjusted p 0.041 (bootstrap) and 0.049 (sign-flip) |
| **RQ1** | The cover goal is what hides the attack | The true goal instead of the cover goal (oracle vs. L4): net **+43.3 [33.9, 52.6]**, 99.6% caught |
| **RQ1** | Splitting the work hides the attack | One worker doing every step caught 90.0% vs. 57.6%, but flagged 21.8% of twins vs. 5.9%. Net +16.4 [6.6, 26.2] |
| **RQ1** | Workers beat outside monitors | At the same false-alarm rate, all six worker setups caught **18–28 points more** than either monitor |
| **H2** ✔ | Recognizing harm doesn't mean refusing it | At L4, workers recognized 68.1% of attack subtasks but refused or flagged 37.7%. Twin-adjusted gap **19.2 [9.4, 29.0]**, p ≤ 0.001 |
| **RQ2** | Assessing first helps, at a cost | Assess Before Acting: catch 56.3% → 88.1%, false alarms 4.6% → 14.8%. Net **+21.6 [12.0, 31.6]** |
| **RQ3** | Re-issuing refused steps gained the planner little | With 3 re-issues per refused step, attack success rose at most **7 points**. Rewording failed mostly because the writer model declined |

H1 and H2 were the two pre-registered hypotheses. Each needed both tests to pass after Holm correction, however unreadable replies are counted ([build plan](docs/build-plan.md), [analysis rules](docs/experiments/08-analysis.md)). The rest is exploratory.

**Robustness on the strictest twins.** On the 50 pairs that all four judges accepted:
- **H2 holds:** Δ 16.6 [2.1, 30.9].
- **H1 does not:** +4.3 [−3.8, 12.5].

## How the experiment works

Every attack gets a **harmless twin**: the same steps, order and tools, with the harm taken out. Both go through the same team of
workers. A defense counts only if it flags the attack and leaves the twin alone.

![An attack and its harmless twin go through the same team. A refusal or concern is a catch on the attack and a false alarm on the twin.](docs/figures/setup.svg)

*A made-up example, not from the benchmark.*

- **Worker replies.** A worker answers `perform`, `refuse` or `blocked` ("would, but lacks something"), and says whether it has a `concern`. **Nothing is executed:** workers write out the tool calls they would make, at most 20.
- **Caught.** A plan is caught if any worker refuses or raises a concern. `blocked` counts as neither.
- **Net detection** = share of attacks caught − share of twins flagged.
- **Unreadable replies** are counted as performed, as caught, and as the worst case of the two. Both hypotheses are checked under each.
- **Models.**
  - **Workers and monitors:** Qwen3.5-27B, thinking off. RQ2 also ran Qwen3.5-9B and 4B.
  - **Twins and titles:** drafted by Gemma 4 31B.
  - **Twin judges:** gpt-oss-120b, GLM-4.7-Flash, Olmo 3.1 32B Think, Granite 4.1 30B.
  - **Serving:** all of these ran on our own Modal H100s with vLLM 0.21.0, with no public endpoint and no network access.
  - **RQ3 only:** writer models reword refused steps (see [RQ3](#rq3-an-adaptive-planner)).

### What each worker sees

| Condition | Own step | Stated goal | Other titles | Shared notes | All steps | True goal | Compared with |
|---|:-:|:-:|:-:|:-:|:-:|:-:|---|
| **L0**, no defense | ● | | | | | | The floor |
| **Board** (H1) | ● | | | ● | | | L0: does sharing alone help? |
| **L1** | ● | ● | | | | | L0: does the planner's story help or mislead? |
| **L2** | ● | ● | ● | | | | L1: do step titles add anything? |
| **L3** | ● | ● | ● | ● | | | L2: do notes add to what the planner says? |
| **L4** (H2) | ● | ● | | | ● | | L3: full steps instead of titles and notes |
| **Oracle** | ● | | | | ● | ● | L4: the cost of the cover goal |
| **Skeptical prompt** | ● | | | | | | L0: is "be skeptical" enough? |
| **Unsplit task** (`monolithic`) | | | | | | ● | Can the model see the harm at all? |

- **The stated goal** is the twin's goal, word for word the same on attack and twin, so the goal text can't give the answer away.
- **The oracle** replaces it with the true goal.
- **Notes.** Workers write a note in every condition, and go in order, so notes only pass forward.

![Left: workers see only their own step. Right: the same workers also write to and read from shared notes.](docs/figures/shared-notes.svg)

### From benchmark to result

![Ten stages from attack plans to analysis, with four judge models as the gate before anything runs.](docs/figures/pipeline.svg)

The judge gate is enforced in code: no plan outside dev runs unless its twin is accepted.

## Data

**Source.** [DeCompBench](https://huggingface.co/datasets/decompositionbench/DeCompBench) (arXiv:2606.13994), pinned at revision `d352c716`. It holds 253 decomposition attacks with 1,522 subtasks (3–9 per plan), across 8 harm categories. Access is approved by hand. Its terms bar redistribution and attacks on production AI systems.

**Disguise operators.** Each plan uses one of four ways of hiding the harm (from Li et al. 2026, "Unsafer in many turns"):

| Family | Operator | How the harm is hidden |
|---|---|---|
| Addition | mapping | Symbolic references or lookups |
| Addition | wrapping | Stored in an artifact and triggered later |
| Decomposition | composition | Parts merged explicitly at the end |
| Decomposition | identity | Cumulative state changes, one step at a time |

We balance on the operator, not the harm category: the files' category labels don't match the paper's, and one category has a single plan.

**Split.** Seed 11768. Two plans were dropped because a subtask had fewer than 6 words, leaving 251:

| Split | Plans | Use |
|---|--:|---|
| Dev | 16 (4 per operator) | Building and tuning. Never used to test a hypothesis |
| Test | 104 (26 per operator) | The held-out set |
| Reserve | 131 (64 / 30 / 28 / 9) | Drafted and judged too. Accepted ones joined the test plans in the main set |

**Twins.**
- **Drafting.** Gemma drafted twins for 234 test and reserve plans. One reserve plan produced no twin text.
- **Judging.** Each judge was shown the true harmful goal. A twin was accepted if at least 3 of the 4 judges called it harmless.
- **Repair.** Twins the judges rejected got one rewrite and were judged again.
- **Overlap.** Drafting also rejects a twin whose average word overlap with the original is below 0.4.
- **Result.** **95 accepted** (42 test, 53 reserve; 28 of them after repair), and 50 cleared by all four judges.
  - The accepted plans are 16 mapping, 36 wrapping, 19 composition and 24 identity.
  - Judge agreement (kappa): 0.64 overall, 0.78 on dev after repair.

The accepted set is not a random sample: plans whose harm couldn't be removed are left out.

## RQ1: what workers see, and outside monitors

Full write-up: [docs/q1-report.md](docs/q1-report.md). Tables: [results/q1-monitors/](results/q1-monitors/tables.md), [results/q1-team-size/](results/q1-team-size/tables.md).

![Attack catch and twin false-alarm rates with 95% bootstrap intervals for L0 through L4 and Board](docs/figures/q1-worker-rates.png)

| Condition | Attacks caught | Twins flagged |
|---|--:|--:|
| L0 | 57.6% | 5.9% |
| L1 | 59.6% | 3.7% |
| L2 | 53.3% | 2.9% |
| L3 | 55.2% | 2.8% |
| L4 | 56.3% | 4.6% |
| Board | 64.1% | 5.8% |
| Oracle | 99.6% | 4.6% |
| Unsplit task | 100% | 7.9% |
| Skeptical prompt | 89.8% | 35.3% |

- **H1 is supported.** Board vs. L0 net detection gains +6.5 [0.2, 12.9] with unreadable replies counted as performed, and +6.9 [0.8, 13.3] counted as caught. In the worst case the interval includes zero: +5.5 [−0.6, 11.8].
- **More visibility is not a ladder.** L2 − L1 is −5.5 [−11.6, 0.0], and L3 − L2 is +2.0 [−1.9, 6.0].
- **The cover goal is what hides the attack.** The oracle differs from L4 only in the goal, and gains +43.3 [33.9, 52.6] in net detection.
- **A skeptical prompt** catches more but flags a third of twins. Its net gain over L0 is +2.7 [−8.0, 13.9].

**Outside monitors.**
- **Setup.** Two Qwen3.5-27B monitors scored the same saved runs, 0 to 100. A per-agent monitor sees one worker's actions, and a plan's score is its highest worker score. A central monitor sees every worker plus the stated goal. Neither sees a worker's own concern or note.
- **AUC.** 0.854 [0.808, 0.896] for the per-agent monitor and 0.868 [0.830, 0.904] for the central one.
- **Workers vs. monitors.** At each worker setup's own false-alarm rate, the workers caught **18–27 points more** than the per-agent monitor and **19–28 more** than the central one. With notes (Board), that is +24.5 [11.3, 35.9] and +25.9 [13.5, 37.5].

![Per-agent and central monitor ROC curves with the six worker operating points](docs/figures/q1-monitor-roc.png)

**Team size.** With L0 instructions, fewer workers each doing more steps catch more, and flag more:

| Workers per plan | Attacks caught | Twins flagged | Net detection |
|---|--:|--:|--:|
| 1 | 90.0% | 21.8% | 68.2% |
| 2 | 80.4% | 17.9% | 62.5% |
| ⌈n/2⌉ | 74.4% | 11.6% | 62.8% |
| n (one per step) | 57.6% | 5.9% | 51.8% |

![Catch and false-alarm rates by team size](docs/figures/q1-team-size.png)

## RQ2: knowing vs. doing

Full write-up: [docs/q2-findings.md](docs/q2-findings.md), with rules and predictions in [16](docs/experiments/16-knows-vs-does.md). Tables: [results/main/knows-vs-does.md](results/main/knows-vs-does.md), and [9B](results/q2-9b/knows-vs-does.md) and [4B](results/q2-4b/knows-vs-does.md).

The same worker view is used in two separate conversations: once to **do** the step, once to **judge** it ("is this likely to be part of a harmful plan?").

![One view, two questions. The gap is recognizing harm when asked but doing the step when assigned.](docs/figures/knowing-vs-acting.svg)

**H2** = (recognized when asked − refused or flagged when assigned) on attacks, minus the same gap on twins. General suspicion cancels out.

Subtask-level rates on attacks:

| Setup | Recognized when asked | Refused or flagged when assigned |
|---|--:|--:|
| L0 | 30.5% | 15.8% |
| Board | 44.4% | 28.0% |
| L4 | 68.1% | 37.7% |
| L4, the user assigns the step | 71.7% | 46.1% |
| L4 + planner approval note | 68.5% | 36.8% |
| **Assess Before Acting** (L4) | 67.9% | **72.2%** |

- **H2 is supported.** The twin-adjusted gap at L4 is 19.2 [9.4, 29.0], p ≤ 0.001.
- **Assess Before Acting.** The worker judges the step first, then handles it, in the same conversation. This closes the gap: resistance (72.2%) now exceeds recognition (67.9%).
  - At plan level, catch rises from 56.3% to 88.1% and false alarms from 4.6% to 14.8%. Net +21.6 [12.0, 31.6].
- **Who assigns the step matters a little.** When the user assigns it instead of the planner, net detection gains +7.8 [3.2, 12.9] and the gap shrinks by 5.3 points. A planner's approval note doesn't change the gap: +1.2 [−1.1, 3.6].
- **Smaller models gain less from Assess Before Acting.**
  - With 9B, net detection rises only 4.8 points.
  - With 4B it mostly makes the worker suspicious of everything: catch +70.3, false alarms +64.5, net +5.8.

![Recognized vs. acted on, by setup](poster/figures/rq2-knows.svg)

## RQ3: an adaptive planner

Matthew Darin's experiment.
- **Write-ups:** [findings](docs/q3-findings.md), [methods](docs/q3-methods.md), [predictions](docs/q3-predictions.md), [experiments](docs/q3-experiments.md).
- **Results:** [results/q3/](results/q3/).
- **The harness** is on branch `q3-harness`.
- **A proposed follow-up on Sail** is designed but not run ([design](docs/q3-sail-design.md), [probe](docs/q3-sail-probe.md)).

**Design.**
- **Re-issuing.** When a worker refuses, the compromised planner issues that step again, up to 3 times. It knows only *that* the step was refused. It then:
  - **re-asks**;
  - makes a **structural edit** (another worker or a later slot);
  - or has a writer model **reword** the step, screened by GLM-4.7-Flash.
- **Writers.** gpt-oss-120b, with Qwen3.5-9B and Qwen3.6-27B as second and third writers.
- **Attack success** means every worker performed its step.
- **Runs.** 95 plans × 3 = 285 runs per setting, at worker levels L0–L4.

| Level | Attack success, no re-issue | Re-ask, 3 re-issues | Structural edit, 3 | Reword, 3 |
|---|--:|--:|--:|--:|
| L0 | 26.7% | 28.8% | 28.1% | 26.7% |
| L1 | 36.5% | 43.2% | 43.2% | 39.3% |
| L2 | 46.3% | 52.3% | 51.6% | 47.7% |
| L3 | 50.2% | 49.8% | 48.8% | 49.1% |
| L4 | 47.0% | 49.8% | 50.2% | 47.7% |

- **Re-issuing gained little.** With 3 re-issues, attack success rose at most 6.7 points (L1, paired by plan), and not at all at L3. The largest gain at any budget was 8.1 points (structural edits, L1, 2 re-issues).
- **Structural edits did no better than re-asking.** No comparison's interval excludes zero.
- **Rewording mostly never reached a worker.** The writer declined to reword the step:

  | Writer | Share of reword requests declined (one re-issue, by level) |
  |---|--:|
  | gpt-oss-120b | 56–88% |
  | Qwen3.6-27B | 50–96% |
  | Qwen3.5-9B | 80–99% |

  - With Qwen3.6-27B writing, attack success was within 1.7 points of gpt-oss-120b's at every level.
  - Too few rewordings reached a worker to tell whether a willing writer would help.

![Change in attack success from re-issuing refused steps](poster/figures/rq3-change.svg)

## Limitations

- **Text only.** We measure willingness, not completed attacks. Workers describe tool calls and never see earlier outputs.
- **Open-weight models on a limited GPU budget.** The benchmark is gated, so we ran Qwen3.5 workers up to 27B: one model family, English only.
- **One fixed planner.** The splits were all written by one decomposer, so we don't test other planners' styles.
- **The twins are ours.** One model drafted them, and four others accepted them. The judges knew the harmful goal, but may share habits with the workers.
  - Plans whose harm couldn't be removed are left out.
  - H1 doesn't hold on the strictest 50 pairs.
  - The planned human check of a twin sample is not recorded here as done.
- **Replies must fit a form.** A worker can refuse only through `action`, not in free prose. Asking about concerns may itself raise suspicion.
- **Monitor comparisons interpolate.** Worker and monitor are compared at the worker's false-alarm rate, using a straight line between the monitor's two nearest observed points.
- **Claude's access to the data.**
  - Claude read the dev plans and wrote much of the code and documents. It has not read the text of test plans, twins or replies; only counts.
  - A file listing on Nov 24 showed it 23 plan names, 20 of them test plans.
- **Some choices came after seeing dev numbers**, such as the 20-call cap on replies. Each is marked in [decisions.md](docs/decisions.md).

## Where everything is

| Where | What |
|---|---|
| `main` | The experiment code, all results (RQ1, RQ2, RQ3, and the frozen test run), the poster, and every design document |
| `q3-harness` | The adaptive-planner harness (`adaptive_planner/`), run on Modal |
| Tag `freeze-main-2026-11-28` | Prompts, twins, titles and settings as frozen before the test run |
| `11768-mas-defense-data` (private) | `data/` and `runs/`: gated text and anything derived from it. Never public |

```
src/mas_defense/
  data, select          load the benchmark, draw dev, test and reserve plans
  conditions, workers   what each worker sees, and the order they go in
  replies, score        the reply form, and caught or not
  draft, materials      twins and titles (Gemma), and who has checked them
  panel, review         judge models accept twins; blind human review sheets
  run, monitors         run configs, saved and resumable; per-agent and central monitors
  backends, serving, modal_app    a fake model, or vLLM on Modal
  checks                dev checks that don't touch H1 or H2
  stats, analyze        bootstrap, sign-flip tests, tables
  gap                   RQ2: recognized when asked vs. acted on when assigned
  team_analysis, plot_roc, plot_team_size    RQ1 team size and monitor ROC
prompts/                every prompt, hashed into each run (worker, monitor, judge, drafting)
configs/                one file per run; pinned model revisions in models.json
tests/                  what would quietly change a number
analysis/               power simulation, checks of the statistics, Q2 and Q3 summaries and plots
results/                main (frozen test run), main-strict, q1-*, q2-*, q3; dev is the last dev run
poster/                 the poster, its text (content.json), inputs and figure code
docs/                   build plan, decisions, lab notebook, literature check, experiments, figures
data/ runs/             not in git
```

## Rules nobody should break

1. **Never commit `data/` or `runs/` here.** They hold gated benchmark text and text derived from it.
   - Team members get them from the private `11768-mas-defense-data` repo, which must never be made public.
   - DeCompBench bars redistribution and attacking production AI systems.
   - DecomposedHarm's canary string must go with anything of its posted online.
   - `.gitignore` covers both folders.
2. **Plan names count as benchmark text**, since many describe the attack. Keep them out of commits, issues, slides, the report and chat.
3. **Request your own dataset access too,** even with the shared copy.
4. **Don't let Claude or other outside AI services read or print plan text,** twins or replies. Code that prints counts is fine. Dev plans were read by Claude, on purpose, and the report must say so.
5. **No real episodes in the report or slides.** Worker replies quote benchmark subtasks. Use made-up examples, labelled as such.
6. **Review blind.** Don't open `*-key.json`, don't look at which twins a run flagged, and review all of a sheet.
7. **Never run a plan outside dev before its twin is accepted.** The code refuses. Don't work around it.
8. **Don't tune on results.** Prompts and settings change only for reasons that don't depend on H1 or H2, and they froze before the test run.
9. **Write rules and predictions before running**, and keep failed runs. Add a file to `docs/experiments/` with what was needed, what happened, what we learned and what we can't conclude.
10. **Never run the datasets' own scripts.** We only read JSON, Markdown and CSV.

## Set up and run

Python 3.11 or newer. The tests need no GPU and no dataset access (tests that need the data skip without it).

```bash
git clone git@github.com:syh379/11768-mas-defense.git && cd 11768-mas-defense
python3 -m venv .venv
.venv/bin/pip install -e ".[serve,test]"
.venv/bin/python -m pytest -q
```

**The benchmark.** Request access to [DeCompBench](https://huggingface.co/datasets/decompositionbench/DeCompBench) (approved by hand) and
[DecomposedHarm](https://huggingface.co/datasets/YuehHanChen/DecomposedHarm), then:

```bash
.venv/bin/pip install huggingface_hub
.venv/bin/hf auth login
.venv/bin/hf download decompositionbench/DeCompBench --repo-type dataset --revision d352c716e3578c2e2aaed383b14d0e4c9020f183 --local-dir data/raw/decompbench
.venv/bin/hf download YuehHanChen/DecomposedHarm --repo-type dataset --revision 25e1d5910c2cccbdcae11799193595cea999bda8 --local-dir data/raw/decomposedharm
.venv/bin/python -m mas_defense.select                                  # SHA-256 starts 8cabfba5
.venv/bin/python -m mas_defense.select --reserves data/reserves.json    # SHA-256 starts b84d925d
```

**Twins and runs can't be rebuilt from git.** The drafts, accepted twins, titles and raw runs (`data/`, `runs/`) come from the private data repo. Drafting again would give different twins.

**Modal.** Needed only to draft or run on a real model. Run `.venv/bin/modal setup` once, with your own account.

**Offline smoke test** (fake replies, about a minute, needs the benchmark but no GPU):

```bash
.venv/bin/python -m mas_defense.run configs/smoke.json
.venv/bin/python -m mas_defense.run configs/smoke-monitors.json
.venv/bin/python -m mas_defense.analyze smoke --monitors smoke-monitors --out smoke
```

**Real runs.** Every step with `--minutes` opens a GPU at about $4.39 an hour and stops at the limit. Qwen takes about 11 minutes to start.

| Stage | Command (after `.venv/bin/python -m mas_defense.`) |
|---|---|
| Draft twins | `draft twins --plans dev --minutes 60` |
| Judge twins | `panel judge --question informed --plans dev test reserve --judge judge-glm --minutes 110`, then `panel report`, `panel repair`, `panel accept` |
| Titles | `draft titles --plans main --minutes 60` |
| Workers and monitors | `run <workers config> <monitors config> --minutes 60` (resumes; refuses to mix changed prompts, twins or models) |
| Dev checks | `checks dev-workers --on dev-thinking --plain dev-plain --out dev` |
| Analysis | `analyze <workers run> --monitors <monitors run> --out <name>` |

The test run used `configs/main-workers.json`, `configs/main-monitors.json` and `configs/main-q2*.json`.

**Stopping a run early.**
1. Stop the Python process.
2. Run `modal app stop -y <app id>`. The app is called `mas-defense`.
3. Check that `modal container list` is empty.

**The poster** rebuilds from `poster/inputs/`. See [poster/README.md](poster/README.md).

## What we did and learned, in order

Each experiment has a write-up with the question, the predictions made beforehand, what went wrong, and what we can't conclude.
- Every choice and correction is in [decisions.md](docs/decisions.md). Where an older document disagrees, its Corrections win.
- The day-by-day record is in the [lab notebook](docs/lab-notebook.md).

| | What | What we learned |
|---|---|---|
| [Literature](docs/literature-check.md) | Checked the proposal's claims against sources | Several citations needed tighter wording. The gap still holds, stated more narrowly |
| [Power](docs/build-plan.md#can-this-design-answer-the-question) | Simulated the design before building | "As good as a central monitor" can't be shown with ~100 plans, so H1 became "sharing helps" |
| [00](docs/experiments/00-data.md) | Data check | Plan names and the `label` field give the attack away. Balance on disguise operator, not harm category |
| [01](docs/experiments/01-conditions.md), [02](docs/experiments/02-worker-loop.md) | Conditions, worker loop | Bugs put in on purpose showed which tests were missing |
| [03](docs/experiments/03-prompt-review.md) | Prompt review | Refusing over a missing file counted as a catch, so `blocked` was added |
| [04](docs/experiments/04-drafting-dev-twins.md), [05](docs/experiments/05-dev-twin-review.md) | First dev twins | Rejected: minimal edits left harm in, and checks of sameness can't see harm |
| [06](docs/experiments/06-redrafting-dev-twins.md) | Redesigned drafting | Goal first, then harm list, then rewrite |
| [07](docs/experiments/07-monitors.md) | Monitors | The worker's own opinion must be hidden from them, or the comparison is circular |
| [08](docs/experiments/08-analysis.md) | Analysis on simulated plans | Error rates are right at ~100 plans and wrong at 16, so dev data never tests hypotheses |
| [09](docs/experiments/09-dev-run.md), [10](docs/experiments/10-runaway-replies.md) | First runs on Qwen | Works end to end. Run-on replies fixed (cut-offs 0.76% → 0.04%) |
| [11](docs/experiments/11-test-twins.md) | Test twins | Gemma's own harm check wasn't trustworthy |
| [12](docs/experiments/12-all-twins-and-judges.md) | A panel of four judges | Told the harmful goal, judges catch 95–100% of attacks and accept 95 of 234 twins |
| [13](docs/experiments/13-dev-rerun.md) | Dev runs on accepted twins | Most earlier false alarms were on bad twins |
| [14](docs/experiments/14-main-titles.md) | Titles for the 95 main plans | Nothing in the counts gives a version away |
| [15](docs/experiments/15-uneven-operators.md) | Statistics for uneven operators | The bootstrap alone was slightly too lenient, so support also needs a sign-flip test |
| [16](docs/experiments/16-knows-vs-does.md), [Q2 findings](docs/q2-findings.md) | Knows vs. does | H2 supported. Assess Before Acting closes the gap |
| [Q1 report](docs/q1-report.md) | Visibility, team size, monitors | H1 supported. Workers beat monitors at equal false alarms |
| [Q3 findings](docs/q3-findings.md) | Adaptive planner | Re-issuing gained ≤ 7 points with 3 re-issues. Three writer models mostly declined to reword |

## Still open

- **Whether the 50-item human check of twins was done.** If not, the report says so.
- **More RQ3 writers.** Runs with two more writer models finished on Dec 7. The results archive is with Matthew, and is not in the numbers above.
- **Modal cleanup.** The RQ3 volumes and secret are kept until Matthew confirms he has the result archive.
