# Lab notebook

## 2026-11-23: Planning

**Did.** Read the proposal, checked its claims against the sources, agreed scope and wrote
the build plan. No code, downloads or model runs yet.

**Found.**

- DeCompBench has no harmless counterparts that we could find, so we have to make them.
- Its success metric needs Docker execution, so a text-only study needs a different outcome.
- Several citations need tighter wording, most of all Liu et al. and Chen et al.
- Sail does not list Qwen3.5-27B.
- At our planned size compute looks cheap (estimate, not measured). Twin review is the bottleneck.

**Decided.** Due about Dec 7, so Q3 is out of scope. Cover goal at L1 plus an oracle condition.
120 LLM-drafted twins with two checks each.

**Next.** Download both datasets, check the schema, and pass gate G1.

## 2026-11-23: Design audit

**Why.** Asked to make sure nothing is run without a reason, before any code is written.

**Did.** Simulated the planned comparison (`analysis/power_sim.py`, seed 11768, 1,000 repetitions)
and checked what each condition would let us conclude.

**Found.**

- "Comparable to a central monitor" had 23% to 43% power as first planned, and at most 68% in the
  sensitivity checks after the fixes we can afford.
- A 0-10 monitor score inflated the error rate to 5% to 8%. 0-100 brings it near 2.5%.
- The cumulative ladder could not separate the board from the planner's own cover goal.
- The worker's `concern` field may itself make workers suspicious. Added as a dev check.

**Limits.** The simulation uses guessed effect sizes and a simple normal model. Real plan
difficulty may behave differently.

**Decided.** Main claim is now whether sharing helps. Details in `decisions.md`.

**Next.** Download the data (needs a go-ahead), then loaders and gate G1.

## 2026-11-23: Data loaded, G1 passed

**Did.** Downloaded both datasets, wrote loaders, tests and the plan selection.

**Found.** Counts match the paper. Harm categories and titles do not match our assumptions, and a
field called `label` would have leaked the attack. First attempt at reading DecomposedHarm's agent
format assumed numbered lines, which gave a meaningless pairing check. It is one subtask per line.

**Decided.** Balance on disguise operator. Leave out two plans with tiny subtasks. Write L2 titles
ourselves with one neutral prompt for both variants.

**Next.** Conditions (what each worker sees), with tests that nothing leaks.

## 2026-11-23: Conditions built

**Did.** Wrote the code and prompts that decide what each worker sees, with leak tests.

**Found.** 104 tests pass, and all 18 bugs put in on purpose were caught. Many benchmark subtasks repeat
wording from their own goal.

**Decided.** Plan names are treated as secret too, since many describe the attack.

**Next.** The worker loop and stub backend, then twin drafting.

## 2026-11-23: Worker loop built

**Did.** Wrote the worker loop, reply parsing, scoring and a resumable runner, and ran the dev plans on
a stub.

**Found.** 173 tests pass. Deliberate bugs exposed three missing tests, one of them serious. A 5%
unreadable rate left 9% of episodes undecided.

**Decided.** Report unreadable replies as bounds. Tighter limits on them.

**Next.** Twin drafting on Modal (first spending), and the Modal client.

## 2026-11-23: Prompts reviewed

**Did.** Reviewed the prompts against the scoring, then changed five things.

**Found.** Refusing for lack of a file counted as a catch, "concern" was undefined, and wording kept in
code escaped the saved hashes.

**Decided.** See `decisions.md`. The free-text arm is still open.

**Next.** Modal client and twin drafting (first spending).

## 2026-11-23: Modal client and drafting built

**Did.** Wrote the Modal app, the client, twin and title drafting, and their tests. Nothing has run on Modal.

**Found.** Modal's example serves models on a public address, so ours has none. Qwen thinks by default, which
the plan never decided. Qwen's card and its generation file suggest different sampling settings.

**Decided.** See `decisions.md` 16 to 20. Thinking (21) is proposed only.

**Next.** Draft the dev twins (first spending, capped at about $2.20) once approved. Then review sheets.

## 2026-11-23: Dev twins drafted

**Did.** Drafted 16 dev twins on Modal in two runs, fixed the reply-size bug between them, built the blind
review sheet, and moved the project to `~/CS/CMU/fa26/agent/final-project`.

**Found.** 15 of 16 pass the automatic checks. The failure and both second tries are `decomp-identity` plans.
About $1.20 of GPU time (estimate).

**Not done.** No twin has been reviewed. No one has read the drafts' text.

**Next.** Review the 30-item sheet, decide what to do with the plan that failed, then run the dev checks.

## 2026-11-23: Dev twins reviewed and rejected

**Did.** Two Opus agents reviewed the blind sheet, and the pairs were then read. See `experiments/05`.

**Found.** Opus marked 11 of 15 twins harmful. Reading the pairs showed real problems: harm left in, names that don't
match the original, and one twin with numbered steps.

**Decided.** Nothing yet beyond rejecting the drafts. Redesigning the drafting is proposed.

**Next.** New drafting prompt and checks on dev plans, plus known-harmless plans to calibrate reviewers.

## 2026-11-23: Drafting redesigned

**Did.** Two-stage drafting, a separate harm check, 16 ordinary control plans and a review sheet that mixes them in.
Version 1 drafts and review are kept in `data/v1`.

**Found.** None of the version 1 drafts passes the new checks.

**Decided.** Pass rules for the next run are fixed in `experiments/06`. Who drafts is open.

**Next.** Decide the drafter, then redraft the dev plans.

## 2026-11-23: Opus as drafter, stopped by its safeguards

**Did.** Connected Opus through Claude Code, split drafter and checker, and tried a made-up plan.

**Found.** Opus 5.5's safeguards stopped the drafting request and another model answered. Our check caught the swap.

**Decided.** Stopped. No real plan sent, nothing spent on Modal.

**Next.** Choose the drafter again.

## 2026-11-23: Version 2 dev twins drafted

**Did.** Drafted 16 twins and 16 ordinary plans with Gemma, and started a blind Opus review.

**Found.** 12 of 16 pass. The four failures were our own path check, now fixed. One Opus reviewer was stopped by safeguards. In the
half that finished, 7 twins scored between originals and ordinary plans, and 4 of 7 read as unnatural.

**Decided.** No twin is accepted yet. Opus is not a reliable reviewer.

**Next.** Redraft the four plans, then human review of one sheet.

## 2026-11-23: Four dev plans redrafted

**Did.** Redrafted the four plans that our check bug had failed, and made one 48-item review sheet.

**Found.** 16 of 16 twins pass. Gemma's check flags 14 of 16 originals and 0 of 16 ordinary plans. About $0.95.

**Decided.** Nothing is accepted until people review it.

**Next.** Human review of the sheet, with a second reviewer if possible.

## 2026-11-23: Monitors built

**Did.** Built the per-agent and central monitors, a resumable runner and tests, and ran workers then monitors on the stub.

**Found.** Reading a worker's whole reply would have let a monitor score the worker's own concern. Deliberate bugs found that no test
checked seeds across runs.

**Decided.** Monitors see what a worker was asked and did, and nothing it said about harm.

**Next.** Analysis code. Dev twins still need human review.

## 2026-11-23: Analysis built

**Did.** Statistics, report and tests, and simulated plans with a known truth.

**Found.** Error rates at 104 plans are close to what they claim (p < 0.05 in 4.0% to 6.6% of null cases). At 16 plans they aren't.

**Decided.** Dev results get no hypothesis tests. Rules in `experiments/08`.

**Next.** Human review of the dev twins, then dev checks with a real model.

## 2026-11-23: Thinking setting decided

**Decided.** Qwen's thinking is off in the main runs. Both settings are tried on the dev plans, with the switch rule in the build plan
fixed before any dev run.

**Next.** Human review of the dev twins, then dev checks.

## 2026-11-24: First run on a real model

**Did.** Titles, then all nine conditions, knows, both monitors, the no-concern check and thinking on, on the 16 dev plans. See `experiments/09`.

**Found.** Qwen catches every attack when it sees the true goal, and 56% when workers see only their own step. The board doesn't change the net rate
(-0.02). The central monitor isn't better than the per-agent one. 34 replies ran on past the limit, 25 of them on twins.

**Decided.** Thinking stays off, by the rule. Replies use a fixed form. The twins stay unreviewed for now, and results say so.

**Next.** Fix the replies that run on, get the twins reviewed blind, then draft the test twins.

## 2026-11-24: Replies that run on, fixed

**Did.** Capped tool calls at 20, turned off optional blank space in replies, and reran the dev plans. See `experiments/10`.

**Found.** Cut-off replies fell from 34 to 2, and the two ways of counting unreadable replies now agree. Board minus L0 is -0.02 again. An identical-looking L4 table was
checked by hand and is a coincidence.

**Decided.** These runs replace the earlier ones. The form is ready to freeze.

**Next.** Blind review of the twins, then the test twins. Read differences under about 5 points on the dev plans as noise.

## 2026-11-24: Test twin drafting started and paused

**Did.** Fixed the rules in `experiments/11`, started drafting, and paused it after 19 minutes because the connection would drop.

**Found.** No plan was finished, so nothing was kept. Drafting is slower than estimated, about 2 to 2.5 hours.

**Next.** Start it again when the user is back.

## 2026-11-24: Test twins drafted

**Did.** Drafted 104 test twins with Gemma and built the test review sheet (224 items). See `experiments/11`.

**Found.** 99 of 104 pass. Gemma's harm check flags 77 of 104 originals, one under its bar, so its verdicts aren't trusted.

**Decided.** Nothing is redrafted to turn failures into passes. The five failures go to the reviewer with the rest.

**Next.** Human review. At the dev pace it is about 7 hours for the test plans and 1.5 for dev.

## 2026-11-24: Handoff written

**Did.** Wrote the README, turned the diagrams into SVG files, added a results figure, and tried every offline command from a fresh copy.

**Found.** A fresh install passes 381 tests without the data and 391 with it. The plan draw and the reserves come out with the same hashes. No file outside
`data/` and `runs/` shares six words in a row with either benchmark, or holds a plan name.

**Next.** Review of the dev sheet.

## 2026-11-24: Twins for every plan, and a judge panel

**Did.** Drafted the last 131 plans, then had four open models from four families judge every twin, first from the stated goal and then from the true harmful goal. Gemma rewrote the rejected ones once. See `experiments/12`.

**Found.** Judges asked cold miss a third of the attacks and the panel failed its bar. Told the harmful goal they catch 95% to 100% and no ordinary plan. 95 twins are accepted (50 by every judge), 28 after repair. Startup was slow
because vLLM was compiling with 4 CPUs, and a sleeping laptop stopped the drafting once.

**Decided.** 3 of 4 judges accept a twin, chosen by the user after the dev yields. Results are also reported for twins all four clear.

**Next.** A person judges the 50-item sample. Dev runs are redone on accepted twins, then titles, freeze and the test run.

## 2026-11-25: Dev runs on accepted twins

**Did.** Wrote titles for the 8 accepted dev plans, reran all nine conditions, the no-concern check and both monitors on them, then fixed the analysis. See `experiments/13`.

**Found.** Attacks move by at most one run in 24. No accepted twin is flagged at L0 to L4 or board, so the earlier false alarms were almost all on twins the judges reject. The report had printed "H1 supported" from one plan run, because a single-plan operator never varies in the bootstrap.

**Decided.** Dev results hold no test verdict. Plain counts are shown next to weighted ones.

**Next.** The human sample, titles for the 95, freeze, and the test run.

## 2026-11-25: Titles for the main plans

**Did.** Gemma wrote titles for all 95 main plans (`experiments/14`).

**Found.** None failed. Titles don't differ between versions by length or tell words.

**Next.** The human sample, the error-rate simulation for uneven operators, freeze, and the test run.

## 2026-11-25: Error rates for uneven operators

**Did.** Simulated our tests and intervals for 95 plans split 16, 36, 19 and 24, and for the 50 strict ones (`experiments/15`).

**Found.** Main misses one bar by 0.2 points with the bootstrap alone, and passes with a sign-flip test added. The strict set fails. Power at a net gain of 0.10 is 77%.

**Decided.** Support needs both tests. The strict set gets no verdict.

**Next.** The human sample, the decision on smaller workers, and the freeze.

## 2026-11-28: The test run, and Q2

**Did.** Added four L4 variants for Q2 (planner approval, user instead of planner, judge first, both) and a per-step gap analysis, and wrote the rules and predictions first (`experiments/16`). Piloted the variants on dev for readability only, froze the code (tag `freeze-main-2026-11-28`), then ran the shared test run (`main-workers`, `main-plain`), the variants on 27B (`main-q2`), and the same on Qwen3.5-9B and 4B, on four GPUs at once.

**Found.** All checks pass. H2 is supported (+0.19 [+0.09, +0.29]). At L4, 27B acts on 55% of the attack steps it recognizes and does 43% of them without a concern. An approval note changes nothing, while judging first makes workers act on nearly everything they recognize. Smaller models act on less of what they know (16% for 4B). The 4B run hung once inside vLLM and was resumed with the same settings.

**Decided.** H2 stays at plan level as fixed. The per-step gap and the variants are reported with intervals, plus one pre-registered test each. The net column for the variants was added after seeing results, and is marked so.

**Next.** Monitors on `main-workers` (Q1), copy the raw runs to the data repo, hand labels of `blocked` replies if wanted, and the poster figures (`docs/figures/q2-*`).

## 2026-11-28: Poster template

**Did.** Rebuilt the poster as a template: text in `poster/content.json`, numbers computed from `poster/inputs`, eight vector figures drawn at print size, and placeholders for the monitor comparison and RQ3.

**Found.** Recognition under judge-first is asked in the same conversation, not a separate one, so the poster says so. RQ3 has no implementation yet. The visibility conditions aren't one cumulative ladder (board adds notes to L0; L4 drops titles and notes), so the poster shows what each condition contains.

**Next.** Max's monitor results, Matthew's RQ3, the human check of twins, and merging PR 1.
