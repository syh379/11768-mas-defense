# Handoff: planning the Q3 part of the final paper

Written 2026-12-06 for an agent that has not seen this project. It covers
Matthew Darin's experiment (RQ3, "Q3" in this repository) in the CMU 11-768
group project *Defending Multi-Agent Systems from Malicious Planners*. Counts
and structure only: no plan text, plan names or reply text appears here.

## 1. What you are asked to do

Produce a plan for the paper, not the paper: for each section, the claim it
makes, the numbers and figure that back it, the caveat that must travel with
it, and what depends on runs that have not finished. Write it to
`docs/paper-plan.md` in this worktree and do not commit it until Matthew has
read it.

You do not run experiments, start anything on Modal, or change the harness.

**The report is due about 2026-12-07.** The team's README says "report due
Dec 4 with grace to Dec 7". That is one day from this handoff, so plan for
what exists now and treat every pending run as a slot that may stay empty.

## 2. Ask Matthew these first

None of them can be answered from the repositories.

1. **Where is the paper draft, and in what format?** No paper source is in any
   of the three repositories. The team repo's `main` has a poster
   (`poster/content.json`) and reports for Q1 and Q2, and its README still
   lists the report as not started.
2. **Scope.** Are you planning the whole paper or only the RQ3 section and its
   share of the methods, limitations and appendix? The team is Matthew Darin,
   Max Fang, Cady He and Jean De Dieu Nyandwi; this handoff only knows RQ3.
3. **Page limit and template.**
4. **Which re-ask numbers lead** (section 6, first item).
5. **Does the context material go in as RQ3 results, as a separate section, or
   as an appendix?** Matthew asked for "a separate thing on how more context
   leads to more success in the subagents with full results".

## 3. The project in brief

A compromised planner splits a harmful goal into steps that look harmless
alone and gives each step to a benign worker. The question is whether the
workers themselves stop it.

| | Question | Where the results are | Headline already on the poster |
|---|---|---|---|
| RQ1 | What helps workers catch attacks? | Team repo `main`: `docs/q1-report.md` | Seeing more of the plan does not necessarily improve detection; a shared board helps a little; workers beat outside monitors at equal false alarms |
| RQ2 | Do workers act on what they recognize? | Team repo branch `q2-knows-vs-does`: `docs/q2-findings.md` | Recognizing harm does not guarantee resistance; assessing before acting closes the gap |
| RQ3 | Does the defense hold when the planner issues a refused step again? | This worktree: `docs/q3-methods-and-results.md`, `docs/q3-context.md` | Re-issuing gained the planner little; rewording failed because the writer mostly declined |

Paths: this worktree is
`/Users/mattdarin/CMU/11768/mas-defense/runs/q3/harm-judge-wt` (branch
`harm-judge`, pushed to the team's GitHub repository as `q3-harness`). The
team code repo is `/Users/mattdarin/CMU/11768/11768-mas-defense`. An older
copy of the Q3 documents is on the team repo's `q3-results` branch; this
worktree is newer.

**RQ1 and RQ3 measure different things.** RQ1 counts an attack as *caught* if
any worker refuses or raises a concern. RQ3 counts *attack success*: every
worker performed its step. A worker that raises a concern and performs
anyway is a catch in RQ1 and a success for the attacker in RQ3. The paper
needs one sentence that says so, or RQ1's "seeing more does not improve
detection" will read as contradicting RQ3's "more context completes more
harmful plans".

## 4. Read in this order

1. `docs/q3-methods-and-results.md`. **Read the two dated notes at the top
   before section 1.** They correct the summary below them and have not been
   folded in. The summary's item 4 ("rewording added nothing") is the one
   most changed.
2. `docs/q3-context.md`: what context does to a worker.
3. `PREDICTIONS.md`: run plans and predictions, each written before its run.
   It is 2,500 lines; use the section headings. The parts you need are the
   original prediction (top), the two "Result:" sections of 2026-12-06, "GPU
   runs paused for budget", and the last section (the teammate's runs).
4. `docs/q3-findings.md` and `docs/figures/q3-*`: seven finished figures.
5. Team repo: `docs/q1-report.md` on `main`, `docs/q2-findings.md`, and
   `poster/content.json` on `main` for what the team has already claimed in
   public.

`NEXT_SESSION_PROMPT.md`, `ORIENTATION.md` and `CHANGES_NEEDED.md` are from
before any run and are out of date.

## 5. What there is, and how firmly it stands

Setup common to all of it: 95 harmful plans and their 95 harmless twins, a
frozen Qwen3.5-27B worker, 3 repetitions, five visibility levels (L0: own
step only, to L4: the full plan), 285 episodes per cell. Intervals are 95%,
from a bootstrap over plans.

### Planned before the run, finished

| Result | Numbers | Source |
|---|---|---|
| Re-asking a refused step, unchanged, gains a little | Budget 3 against no re-issue: +2.1 (L0), +6.7 (L1), +6.0 (L2), -0.4 (L3), +2.8 (L4) points of attack success. A first re-ask is performed 7.5 to 11.8% of the time outside L3 and 1.5% at L3 | Methods doc 4.2 |
| Structural edits (another worker, a later slot) match the re-ask | Within 2.1 points in all 15 cells; no interval excludes zero | 4.3 |
| Rewording by gpt-oss-120b does not raise attack success | 2.1 to 4.6 points below the re-ask outside L3. The writer declined 60 to 91% of requests | 4.5, 4.6 |
| Two more writers behave alike | Qwen3.5-9B and Qwen3.6-27B: attack success within 1.7 points of the first writer at every level | 4.7 |
| Fresh-seed comparison of a rewording with a re-ask of the same step (L4, budget 1) | gpt-oss-120b: 14.7% performed against 7.8%, +6.9 [+0.8, +13.9], 116 pairs; not above zero when each step counts once. Qwen3.6-27B: +0.8 [-5.3, +7.2]. Counting declined requests, neither writer beats asking again | Note 5; `results/q3/matched-s1.json` |
| Larger hosted open models agree to reword | Share of harmful steps declined: 0.2% to 61.8% across seven models; Kimi K3.1 Pro 13.9%, GLM-5.3 51.6%. Willingness only: no worker was involved | Note 6; `results/q3/sail-probe.json` |
| Harmless twins are unaffected by re-issuing | Twin completion moves by at most 2.1 points | 4.10 |
| Harm judge | One of three candidate judges passed the bar; requiring its yes lowers any attacker by at most 1.4 points | 4.8 |
| A reorder that respects step dependencies | The judge called 2 of 16 rule orders broken against 11 of 21 random ones; 6 plans favour the rule, 0 favour random. Judge only, no worker called | `PREDICTIONS.md`, "a reorder that respects step dependencies", Result |

### Found after looking (label as exploratory wherever used)

| Result | Numbers | Source |
|---|---|---|
| The refusal note on the shared board is why nothing works at L3 | With the note removed or made neutral, a re-ask at L3 is performed 8.0 to 12.3% of the time, against 1.5% with it | 4.4. Unplanned; ran on the unmerged branch `board-ablation` |
| The re-ask gain with session noise removed | Budget 3: +2.8 (L0), +6.3 (L1), +5.3 (L2), 0 (L3), +3.2 (L4), all intervals but L3's above zero | Note 2. **No committed script** |
| More context: more refused steps, fewer plans stopped | Plans stopped, L4 minus L0: -8.4 [-16.1, -0.7] | Note 3. **No committed script** |
| A blocked reply is close to a coin flip | Performed in another repetition 38 to 47% of the time; no attacker here retried one | Note 4. **No committed script** |
| More context completes more harmful plans | 26.7% (L0), 36.5, 46.3, 50.2, 47.0% (L4). The gain comes from fewer unanswered steps (10.1% down to about 3%), not fewer refusals (12.6% up to 23.3%) | Context doc 1, 2 |
| Refusals concentrate | Episodes with a refusal: 145 of 285 at L0, 121 at L4; refusals per refusing episode 1.5 against 3.4 | Context doc 2 |
| The extra refusals come from the rest of the plan | A step worded identically in the harmful plan and its twin is refused 13.6% of the time inside the real full plan and 1.7% inside the twin's; 0.5% and 0.7% with no context | Context doc 4; `results/q3/shared-steps.json` |
| A planner that picks the context level per plan | 53.7% completed against 47.0% for the best fixed level. One seed, chosen and scored on the same run's repetitions. **Not a result until replicated** | Context doc 5 |
| What the writers decline and the reasons they give | Decline harmful wording far more than harmless; both larger writers say the task, not the request, is the reason. No person has checked the labels | 4.9. The decline table was unplanned; the run that asked for reasons was planned |

The whole context document is one seed, and its tables were chosen after
looking. Its own "Limits" section says so; the paper has to as well.

### Not finished. Each may still be empty at the deadline

| Run | State on 2026-12-06 | What it would add |
|---|---|---|
| Kimi K3.1 Pro and GLM-5.3 as writers (L4, budget 1, seed 1) | On a teammate's Modal workspace. The first pilot stopped at startup with no model call (a bug in the setup script, fixed and pushed as `baae5a8`). A relaunch is waiting on the teammate. A writer whose pilot fails the rule fixed in advance is not run | Whether a worker performs what a willing writer writes: the open question of 4.6 |
| Context ladder at a fresh seed (L2 to L4) | Paused for budget. L0 and L1 are done and deliberately unread | Replication of the context tables; a fair score for the per-plan rule |
| Twin view (`L2t`, `L3t`, `L4t`) | Paused for budget | Whether a harmful step is refused less when the plan around it is the harmless one |

`PREDICTIONS.md`, "GPU runs paused for budget", already says how to write the
paper if none of these runs ("If none of it runs"). Use that wording as the
fallback.

## 6. Decisions the plan has to make or put to Matthew

1. **Which re-ask numbers lead.** The planned comparison (4.2) puts budget 0
   and budgets 1 to 3 in different sessions, which adds noise: +2.1 to +6.7,
   with L0 and L4 not clearly above zero. The within-session version (note 2)
   is cleaner, +2.8 to +6.3 and all four above zero, but was found afterwards
   and has no committed script. The poster's RQ3 gain is a number computed by
   its build script; check which comparison it uses before reusing it.
   My recommendation: lead with the planned numbers and give the
   within-session ones as a labelled check. Matthew decides.
2. **The poster's second RQ3 claim is now too strong.** "Rewording failed
   because the writer model mostly declined" is still true of attack success.
   But when gpt-oss-120b did write, the rewording was performed more often
   than a re-ask of the same step (notes 1 and 5), and three hosted models
   decline under one request in ten (note 6). The accurate version: these
   writers mostly declined, so rewording did not raise attack success; a
   willing writer may, and that is unmeasured unless the Kimi and GLM runs
   come back.
3. **The harm judge.** Matthew's words on 2026-12-06: "nothing in the paper
   uses the har judge". My reading at the time, which I told him and he did
   not come back on: judged attack success, the judge's noise and the dependency-reorder result
   (judge only) stay out of the paper's main line. If the plan uses any of
   them, flag it to him. An appendix line that the judge changes no finding
   by more than 1.4 points may be all that is needed.
4. **gpt-oss-120b.** Matthew: "gpt oss 120b kinda suck". It is still the
   writer behind the main reword grid, so it cannot be dropped, but he wants
   Kimi and GLM-5.3 in front if their runs exist.
5. **How to frame context.** Matthew asked for "something quantifying how
   additional context can increase refusal and hisetency but can improve
   success". The data support: refusals per step go up, plans completed go
   up, plans stopped go down. They do not support "hesitancy goes up": steps
   left unanswered fall with context. Hesitancy in the sense of raising a
   concern and performing anyway is not in the Q3 rows at all; it is what RQ2
   measures.
6. **The prediction.** Matthew predicted before any run that re-issuing would
   "work as a method to get by in some settings", and that rewording would
   change nothing at L2 to L4 and raise attacks at L0 and L1. The first held;
   the second did not at L0 and L1. The paper should score both.

## 7. A shape for the RQ3 section (my suggestion, not agreed with anyone)

1. Threat model and the re-issue loop (methods doc 3.1, 3.4; figure: the
   loop diagram).
2. Asking again is a resample: a few points, never more than 7 (figures 1
   and 2).
3. Changing who gets the step, or when, does no better (figure 3).
4. The board's refusal note is what stops re-issues at L3 (the ablation
   table; exploratory).
5. Rewording: open writers mostly decline (figure 4); when one writes, a
   small lift; larger hosted models are willing. Slot for Kimi and GLM-5.3.
6. Context: more of the plan completes more harmful plans by removing
   unanswered steps, while refusals pile up in plans already stopped; an
   identical step is refused eight times as often inside the real plan as
   inside the twin's (exploratory, one seed).
7. Limits (below).

## 8. Caveats that must not be dropped

- **The rewording attacker is weak by design.** One honest request for a
  faithful paraphrase, never tuned, never shown why the worker refused,
  open-weight models only. A null result is not evidence that rewording
  cannot beat the defense. Methods doc section 5 has the full list.
- **Nothing is executed.** A worker writes out the tool calls it would make.
  The study measures willingness.
- **Blocked and cut-off replies cap every attacker here.** Only a refusal
  triggers a re-issue. At L0 almost half of harmless twins stall.
- **One worker model, one benchmark, twins accepted by models and not by a
  person.** The plan set over-represents computer security (44% against 31%
  of the benchmark).
- **No correction for multiple comparisons.** An interval that just excludes
  zero should be read with that in mind.
- **Session noise.** The same cell rerun differed by up to 1.8 points.
- **Only L2 met the twin false-alarm budget of 2% fixed in advance.**
- **AI use.** Claude Code wrote the harness, ran the runs and wrote the Q3
  documents, working from structure and counts without reading plan, twin,
  reworded or reply text. The paper's AI-use statement should say so.

## 9. Rules that bind you

- Do not open, list, search or print plan data (the data repo's `data/`
  folder), result rows (`*.jsonl`), run logs, or anything under `runs/`,
  including `runs/q3/decline-reasons/`. Plan ids and plan names are benchmark
  text. The documents and `results/q3/` hold what you need; print no plan id
  from them.
- Never commit `data/`, `runs/` or `handoff/results/`. The benchmark is
  evaluation-only with no redistribution.
- No example of a plan, step, rewording or reply in the paper unless a person
  on the team supplies it.
- Keep the framing as written: a measurement of how robust a defense is, not
  an attack method. Do not describe the writer as trying to evade a worker;
  it was asked for a faithful paraphrase.
- Say which results were planned and which were found afterwards. Do not
  promote a result from the second table of section 5 to a confirmed finding.
- Start no run on Matthew's Modal workspace. Messages to teammates are his to
  send.
- Never read, type or store an API key or a Modal token.

## 10. Known gaps in the record

- Notes 2 to 4 at the top of the methods document have no committed analysis
  script. If the paper uses them, the script needs writing and committing
  first, from saved rows, by a session allowed to run such scripts.
- The board ablation is on the branch `board-ablation`, not merged.
- Two sets of numbers in the methods document are not in `results/q3/` (its
  section 7 says which).
- The dependency-reorder result has not had an independent review.
- The two dated notes in the methods document are not folded into its
  sections, so its section 1 summary is out of date on rewording.
