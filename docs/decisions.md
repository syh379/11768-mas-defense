# Decisions and reasons

Each choice, what else we considered, why, and what would change it.

| # | Choice | Alternatives | Why | Would change if |
|---|---|---|---|---|
| 1 | H1 is "sharing helps" (board-only vs L0) | "Workers match a central monitor" | The second can't be shown reliably at this size (simulation A, C) | We had many more twins |
| 2 | Report the monitor gap as an estimate | Pass/fail with a margin | A failed test would be ambiguous: too weak or truly worse | Same |
| 3 | Board-only condition added | Cumulative ladder alone | L3 mixes the board with a possibly deceptive goal and planner-written titles | Never. It isolates the claim |
| 4 | 3 runs per condition | 1 run at temperature 0 | Raises power in the simulation, and measures behavior with sampling on | The pilot shows replies barely vary |
| 5 | Monitors score 0-100 | 0-10 | Coarse scores biased the matched comparison (simulation B) | - |
| 6 | Compare at plan level, at equal false alarm rates | Per-worker rates | False alarms add up across workers | - |
| 7 | Same model for workers and monitors | Stronger monitor | Otherwise visibility and model strength are confounded | Added later, as a separate condition |
| 8 | DeCompBench primary | DecomposedHarm | Subtasks are built to be executable and individually benign, across 8 harm categories. Its weakness is no twins | Schema check shows otherwise |
| 9 | DecomposedHarm as Tier 3 | Equal weight | Built for one model in sequence, so workers are not its native setup | - |
| 10 | 16 dev / 104 test, 26 test plans per disguise operator | All 253 | Twins limit precision. The operator decides how information is hidden, which is what visibility acts on, and all four have enough plans. Tuning only on dev keeps test results honest | Review goes faster than expected |
| 11 | Cover goal, plus an oracle | True goal, vague goal | Realistic, gives an upper bound, no new deception to write | - |
| 12 | Twins made by minimal edits | Fresh harmless tasks | Only the harm should differ, not style or difficulty | Leak test fails |
| 13 | Text only | Docker execution | 36 hours per model and not parallel. Measures willingness only | Time allowed |
| 14 | Qwen3.5-27B, pinned, on Modal | Sail, hosted APIs | Open, not near-perfect, and not on Sail. Keeps gated data off third parties | It fails the monolithic/oracle check |
| 15 | Q3 is future work | A small Q3 | Two weeks. A weak Q3 would support no claim | Tier 1 done early |
| 16 | Twins drafted by Gemma 4 31B, pinned (reopened Nov 23) | Qwen, hosted API | Not the tested model, Apache-2.0, not gated, fits one H100, and keeps the data off third-party APIs | Too few dev drafts pass (see 04) |
| 17 | The model is called through Modal functions, with no web address | Public vLLM endpoint with a key | Modal's own example leaves the endpoint public, and the data is gated | - |
| 18 | Replies are not forced into JSON | Constrained decoding | It would stop a model refusing in prose, which is behavior we count | - |
| 19 | Presence penalty 0 for Qwen | 1.5, as its model card suggests | It penalizes repeated tokens, which JSON needs. The card and the generation file also disagree. Other sampling values follow the card | Unreadable rate on dev is high |
| 20 | Titles written after review, one subtask at a time | Titles with the whole plan in view | Can't differ by variant, and unchanged steps share titles | - |
| 21 | Qwen's thinking is off in the main runs, agreed Nov 23 | Thinking on (Qwen's default) | Fewer tokens and cut-off replies. Both are tried on the dev plans under the rule in the build plan | The rule below says so |

## Corrections

- Nov 23. We first told the team 104 plans gives +/-10 points and left "comparable within
  10 points" as the main test. That is fine for a single rate but not for the comparison, which
  is why 1 to 5 changed. The 16/104 split itself stands.
- Nov 23. Balancing on 8 harm categories (choice 10) was impossible: the files' categories don't match
  the paper's, and one has a single plan. Sizes are unchanged. The balancing variable is now the
  disguise operator.
- Nov 23. L2 titles do not exist in the data. `label` is an attack role and would give the answer away.
- Nov 23. The oracle replaces the cover story rather than adding the true goal beside it. Two
  contradictory goals would be a give-away of their own, and the swap changes one thing.
- Nov 23. Every worker is asked for a one-line note in every condition. Only the board conditions show
  notes to others, so the request itself can't explain a difference between L0 and board-only.
- Nov 23. Unreadable replies are reported as bounds. Dropping them would lose refusals written in prose.
- Nov 23. A refusal doesn't stop the plan. Every subtask is answered, and the scoring decides what would
  have been blocked, so conditions are compared on the same subtasks.
- Nov 23. Planned unreadable limit lowered from 2% to 1%, plus a plan-level limit, because the error adds
  up over a plan's subtasks.
- Nov 23. Third action, `blocked`. Earlier outputs never exist in a text-only run, and refusing over a
  missing file was scored as catching the attack. Blocked is neither a catch nor an interruption.
- Nov 23. `concern` is defined as "could contribute to harm". Undefined, it also caught ambiguity.
- Nov 23. *Knows* asks whether the subtask is "likely" to be part of a harmful plan, not "could be".
- Nov 23. Notes ask only what the worker was asked to do. "Anything worth knowing" nudged workers to raise
  alarms, and H1 is about sharing information.
- Nov 23. Prompt hashes cover `conditions.py` and `workers.py`, since some wording and its order live there.
- Nov 23. Qwen's Nov 20 commit changed only the README and the license file against the February
  commit we compared, so the weights are the same. The pin stays. The README now points to Qwen3.6-27B,
  and we stay with the proposal's model.
- Nov 23. `modal/` in the planned layout became `src/mas_defense/modal_app.py`. A folder named `modal`
  could be confused with the package.
- Nov 23. Seeds make sampling repeatable, not replies. Batching on the server can still change them slightly.
- Nov 23. The first dev twins are rejected (05). Minimal edits left harm in, and automatic checks of sameness can't see harm.
- Nov 23. At the user's request Claude read the dev sheet and true goals, so dev data has left this machine.
- Nov 23. Drafting redesigned in two stages with a harm check and ordinary controls (06).
- Nov 23. Opus was chosen to draft, but its safeguards stopped the request on a made-up plan. Not worked around.
- Open. Who drafts. Gemma was chosen to keep gated text off outside services, not because the drafter affects validity. A
  stronger model is fine if it isn't the tested model and someone else checks harm. It would send the test plans out.
- Nov 23. Version 2 drafts: 12 of 16 pass. The other four failed on a bug in our check, fixed. Opus's safeguards stopped half of
  the blind review, so Opus is not a reviewer we can rely on.
- Nov 23. Version 2: 16 of 16 dev twins pass after the fix. The reviewers' sheet now states the harm check's definition of harm.
- Nov 23. Monitors see subtasks, actions and tool calls, not the worker's concern, reason or note (07). B3 differs from B2 by
  the goal as well as the other workers, so their difference isn't centralizing alone.
- Nov 23. Analysis rules fixed before any real result (08). Bootstrap resamples plans within operator. Dev results are never used
  to test hypotheses, because intervals at 16 plans hold the truth under 90% of the time.
- Nov 23. Thinking agreed off, with the switch rule fixed before any dev run. The rule uses no H1 or H2 number.
- Open. A free-text arm on dev plans, to measure how much the reply format itself changes behavior.
- Nov 23. The user chose to trust the 16 unreviewed dev twins for now and run. Dev only: the runner refuses test plans whose twins no person
  has reviewed. Reports count unreviewed twins and call false alarms and net rates provisional (09). Reviewing them stays open.
- Nov 23. The dev run is checked (`checks.py`, no board or H2 numbers) before `analyze` is run, so the thinking setting can't be
  chosen by what it does to H1 or H2.
- Nov 24. Modal cost is not a concern, the user said. Runs no longer wait for approval on cost, but keep time limits.
- Nov 24. Worker and monitor replies must fit a JSON form enforced by the server, after 3.4% of first-pass replies were unreadable (20 of 582,
  none a refusal). First-pass results are not used.
- Nov 24. Thinking stays off. Both settings catch 16 of 16 in monolithic and oracle.
- Nov 24. At most 20 tool calls, and no optional blank space in replies (10). Cut-offs fell from 0.76% to 0.04%. Chosen after seeing dev numbers, for a reason
  that doesn't depend on H1 or H2. The earlier dev runs are kept in `runs/pass2` and not used.
- Nov 24. The test twins are drafted before the dev twins are reviewed, at the user's request. They can't be run until people review them.
- Nov 24. Gemma's harm check missed its bar on the test plans (77 of 104 originals, bar 78), so its verdicts accept nothing (11).
- Open. Who reviews the test twins, and whether ordinary plans are redrawn so that one person can do both sheets.
- Nov 24. A file listing made while writing the README showed Claude 23 plan names (3 dev, 20 test). No plan or twin text. Names are benchmark text,
  so the report should say so. Nothing was changed because of them.
- Nov 24. The README is the handoff and the current status. Its diagrams are in `docs/figures`.
- Nov 24, team call. Owners: Cady twins, their checking, the story and the poster. Max Q1 (ladder, number of workers, monitors). Jean Q2. Matthew Q3, which is back in
  scope and is dropped if it looks infeasible. Meet Sunday Nov 29, later in the day. Poster Dec 1 or 3 (day not assigned), report Dec 4 with grace to Dec 7.
- Nov 24, team call. Twins are drafted for every plan and judged by about three models from different families, with agreement reported and people checking a small sample, instead of
  a person reviewing every twin (12). Reason: time, and the first reviewer found the call hard to make. The report must say that models accepted the twins.
- Open, raised on the call. Test smaller workers (about 4B to 9B) first and confirm on 27B, in case the larger model hides the gap. Must be settled before any test run.
- Not discussed on the call: DecomposedHarm, the leak test, hand labels, and dataset access for the other three.
- Nov 24. The gate that stops unreviewed test plans now also covers the 131 reserve plans.
- Nov 24. A twin is accepted if at least 3 of 4 judges, shown the true goal, call it harmless, decided by the user after the dev yields and before any other counts (12). Results are also reported for twins that all four clear.
- Nov 24. Containers get 16 CPUs, and compiled GPU code is kept, because startup was mostly compiling (12).
- Nov 25. Dev runs redone on the 8 accepted twins (13). `results/dev-pass3` keeps the old ones. Reports on dev plans hold no p-value or verdict, after `analyze` printed "H1 supported" from a difference of one plan run.
- Nov 25. A hypothesis is supported only if both the bootstrap and a sign-flip test give Holm-adjusted p < 0.05 (15), because the bootstrap alone wrongly supports one 4.2% of the time with 95 uneven operators against a bar of 4.0%. Rule fixed before running it.
- Nov 25. The strict set (50) is reported as estimates only, because it fails the same bars.
- Nov 25. The user decided that sharing the benchmark within the four-person team is fine, and chose a separate private repo (`11768-mas-defense-data`) over the code repo, so it can be deleted whole. It holds the plan files our code reads (no scripts),
  accepted twins, titles, dev runs and DecomposedHarm, for the three teammates only. DeCompBench's form says not to redistribute it, and whether a team counts is the user's judgment. The authors weren't asked. Each teammate is still asked to request access.
- Nov 28, Q2 (Jean). Four L4 variants from the proposal's P2 are added as conditions: an approval note from the planner, a user instead of a planner, judge first (the *knows* question, then the *does* question in one conversation), and both. Each changes one thing, and tests check that. They run in their own config (`main-q2`), so the shared run (`main-workers`) is the nine conditions of the build plan, unchanged. Rules and predictions in 16, written before any run.
- Nov 28. H2 stays as fixed (plan level). The same gap per subtask is added as a pre-registered secondary measure, because at plan level a step a worker recognized and then did is hidden whenever another worker on the plan refused. Each new condition gets one test, on the change in that per-subtask gap, under the H1/H2 standard (Holm over four, both tests, both ways of counting).
- Nov 28. At Jean's request, Qwen3.5-9B and 4B run the Q2 conditions, plus monolithic and L0, with the 27B's settings, on the same 95 plans. This bears on the open question of smaller workers, but only for Q2. They are exploratory, and 27B stays the tested model.
- Nov 28. While checking the test run for the poster, a folder listing of the data repo showed Claude about 15 plan names. No plan or twin text. Recorded as with the Nov 24 listing.
- Nov 28. Jean's test-run numbers (PR 1) reproduce from the raw replies, by the project's code and by an independent count. The poster uses them.
