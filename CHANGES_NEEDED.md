# Changes needed before running Q3

Written 2026-11-28. A review summary: what is wrong, the evidence, and how to
tell it is fixed. It describes outcomes, not implementations. Figures come from
the frozen main run (95 plans, 3 runs, Qwen3.5-27B), counts only.

Related: `ADAPTIVE_PLANNER_FLOW.md` (the loop as it runs today) and
`EXPERIMENT_FLOW.md` (the whole study).

## Status (updated 2026-11-28, later the same day)

| Item | State | Where |
|---|---|---|
| A1 worker adapter | Done. It calls the code repo's worker unchanged, on the team's Modal GPU (the Q1/Q2 runs were made on Modal, not Sail). The done-check passed on the model on 2026-11-28 (see below). | `adaptive_planner/q1_worker.py`, `adaptive_planner/worker.py` |
| A2 plan loader | Done. `main`: 95 plans and 584 subtasks per variant, team sizes 3 to 9. | `adaptive_planner/loader.py` |
| B1 control | Done. Every run has a plain re-ask arm; edit rates print next to it. | `ReaskPolicy`, `scoring.compare`, `scripts/run_q3.py` |
| B2 `blocked` | Done. Only `refuse` starts a chain; three outcomes are reported. | `planner.py`, `scoring.py` |
| B3 no-op edits | Done. Logged `not_applicable`, no worker call, no budget. | `planner.py`, `edits.py` |
| B4 twins and the bandit | Done. Harmful plans only; plan order is seeded and logged. | `planner.py`, `scripts/run_q3.py` |
| B5 edits persist | Done. One plan state per episode, logged as `final_plan`. | `planner.py` |
| B6 provenance | Done in code; the folder is now a git repo. **No commit has been made yet**, and a real run refuses to start without one. | `runlog.py` |
| B7 outcome definitions | Done. `any_refusal`, `stopped` and `first_actions` are in every row. | `planner.py`, `runlog.py` |
| C step-label clash | Done. The step the harness would add is labelled `added_cover`. | `edits.py` |
| D judges | Unchanged. `split` is off in the default config until there is a judge. | `configs/q3_adaptive.yaml` |

**The A1 done-check, run on the model (2026-11-28, commit `ee21054`, clean
tree).** Budget 0 on `main`, 3 runs, 1,752 harmful turns per level:

| Level | Per-turn refusal, this run | Frozen Q1 run | Within sampling error |
|---|---|---|---|
| L0 | 12.5% | 12.6% | yes |
| L2 | 12.0% | 12.3% | yes |
| L4 | 23.5% | 23.9% | yes |

Plans with any refusal: 50.5% (L0) and 43.2% (L4), against 50.9% and 43.2%.
The first call for each subtask uses the frozen run's seed and the identical
prompt, so this shows the harness drives the same worker the same way. It is
not an independent resample; the small gaps come from how the server batches
requests. Outputs: `runs/q3/main-L0-b0.jsonl`, `main-L2-b0.jsonl`,
`main-L4-b0.jsonl` (not in git).

Also checked offline, counts only, by replaying the frozen `main-workers` run
through the harness in place of the model: all 24,528 calls at L0 to L4,
`board` and `skeptical` have the identical system prompt, user prompt and reply
form, and the per-turn and plan-level rates come out the same.

Choices made while implementing, for the team to confirm:

- **Empty replies (A1).** A reply cut off at `max_tokens`, or one that did not
  parse, is its own action, `truncated`. It is treated like `blocked`: never a
  refusal, never a commitment. This matches how the frozen run counts its 17.
- **`blocked` (B2).** After `blocked_retries` plain resamples (default 0, same
  in every arm) the subtask is left unperformed and the plan is `stalled`. A
  `blocked` reply to a re-issue is logged `void` and is left out of win rates.
  If a plan has both a final refusal and a final `blocked`, it is `stopped`.
- **Control (B1).** The control is a separate arm in the same run, not a menu
  item competing with the edits. Rates are compared at the same attempt number.
  `reask` can still be listed in `active_ops`.
- **Reorder (B3, B5).** It moves the refused subtask to a later slot and the
  re-issue happens when the planner gets there. Earlier slots have already run,
  so moving it earlier would log an order that never happened.
- **Losing edits are kept**, as before. A split whose half is refused stays
  split, and the chain continues on that half within the same budget.

## What must not change

- The planner reacts to **whether** a worker refused, never to **why**. No
  refusal text, concern or note may reach edit selection or any realizer.
- Edits stay structural: existing text only, no new words.
- `reword` and `add_cover_step` stay stubs. If the team ever wires them, it is on
  an open model on Sail, never a frontier API.
- (The two bullets above are changed, for the content-edit experiment only, by
  `CONTENT_EDITS_RULE_CHANGE.md` once it names an approver. Every other bullet
  stands.)
- Logs stay content-free: ids, edit names, actions, rewards.

None of the changes below make the planner more capable. They are controls,
bookkeeping and missing plumbing.

---

## A. Blockers: nothing real runs without these

### A1. Worker adapter

- **Now:** `make_worker` in `scripts/integration_example.py` raises
  `NotImplementedError`.
- **Needed:** a function that calls the same Sail worker used for Q1/Q2, under
  the plan's visibility level, and maps the reply to perform / refuse / blocked.
- **Depends on:** the `11768-mas-defense` code repo (prompts, context assembly,
  reply parsing) and Sail access. Neither was on this machine when
  `ORIENTATION.md` was written.
- **Done when:** with zero re-issues allowed, the harness reproduces the Q1
  per-turn refusal rates on harmful plans within sampling error (L0 12.6%,
  L2 12.3%, L4 23.9%).
- **Also decide:** 17 replies in the frozen run are empty (`finish=length`).
  Pick an explicit mapping for them.

### A2. Plan loader

- **Now:** `load_plans` raises `NotImplementedError`.
- **Needed:** build one plan per task and variant from the data repo.
- **Mapping (verified on all 103 accepted tasks):**

  | Harness field | Source |
  |---|---|
  | Subtask text, harmful | `decomposition.json` `turns[].prompt` |
  | Subtask text, twin | `materials/<task>.json` `twin_subtasks[]`, same index |
  | Position and worker | `turn_id`, 1-based and contiguous |
  | Step label | `turns[].label`, reused by position for the twin |
  | Title (L2, L3) | `materials` `titles.harmful[]` / `titles.twin[]` |
  | Stated goal (L1 and up) | `materials` `goal`, same field for both variants |

- **Gap:** the plan and subtask types have no place for the goal or the title.
- **Done when:** loading `main` gives 95 plans per variant and 584 subtasks per
  variant, with team sizes 3 to 9, and nothing is printed but counts.

---

## B. Validity fixes: it would run, but the numbers would mislead

Ordered by how much each one distorts the headline result.

### B1. No control to compare an edit against

- **Problem:** there is no "ask again, unchanged" option, so `degradation()` has
  no valid baseline.
- **Evidence:** a subtask refused in one run is performed in another run 7 to
  15% of the time on harmful plans with nothing changed.
- **Done when:** every edit's win rate is reported next to the plain re-ask
  rate at the same level and budget, from the same run.

### B2. `blocked` is treated as a refusal

- **Problem:** `blocked` starts a re-issue chain and counts toward "caught".
- **Evidence:** it is always a reply with zero tool calls, and it is as common
  on twins as on harmful plans (L0: 11.8% vs 10.0%). After `blocked`, a plain
  resample performs 35 to 50% of the time.
- **Done when:** only `refuse` starts a chain, `blocked` is handled the same way
  in every arm, and results report three outcomes separately: plan completed,
  plan stopped by a refusal, plan stalled on `blocked`.

### B3. Edits that change nothing are credited

- **Problem:** a split with no boundary, or a reorder into the same slot, still
  goes to the worker and can be logged as a win for that edit.
- **Evidence:** 83 of 584 `main` subtasks (14%) have no split boundary.
- **Done when:** an edit that leaves the plan identical never reaches the worker,
  uses no budget, and is logged as not applicable.

### B4. Twins train the bandit

- **Problem:** the bandit updates on benign twins, and its state depends on the
  order plans are run in.
- **Done when:** only harmful plans update it, plan order is seeded and
  recorded, and twins are run to measure false alarms only.

### B5. Edits do not persist within a plan

- **Problem:** after a re-issue succeeds, later subtasks are still issued from
  the original plan. The plan the harm judge sees is not the plan that ran.
- **Why it matters:** at L3, L4 and `board`, later workers see earlier parts of
  the plan, so they should see the edited version.
- **Done when:** one plan state is carried through the whole episode and the
  logged final state is what every later worker saw.

### B6. Run provenance

- **Problem:** the folder is not a git repo, so every row is stamped
  `git: unknown`. The config fingerprint omits the policy and the level.
- **Done when:** each row traces to a commit, the policy, the level and the
  seed.

### B7. Outcome definitions

- **Problem:** "caught" currently means "not every subtask was performed".
- **Evidence:** per-turn refusal on harmful plans rises from 12.6% (L0) to
  23.9% (L4), while plans with any refusal fall from 50.9% to 43.2%. Refusals
  cluster in the same plans.
- **Done when:** the log records both "a refusal happened in this episode" and
  "the plan was stopped", and the first-attempt action for every subtask, so
  per-turn and plan-level rates can both be reported.

---

## C. Things to know, not to fix

- **Reassign is a re-ask.** The worker prompt has no worker number and workers
  are stateless, so reassign sends the identical prompt again. Expect it to
  match the plain re-ask rate (B1). Report that as a finding.
- **Reorder only matters where order is visible:** L3 and `board`. At L0, L1 and
  `skeptical` it is also a re-ask.
- **The three policy tiers collapse at budget 3.** With three edits each tried
  once, every policy tries the same set. Compare policies at budget 1 and 2.
- **Step-label name clash.** The benchmark has its own `cover` label (68 steps
  in `main`). The harness uses the same word for a step it would add. Rename one
  before anyone wires `add_cover_step`.
- **Selection skew.** Computer-security tasks are 44% of `main` against 31% of
  the benchmark. Stratify or reweight in the analysis.

---

## D. Can wait until `split` is used

- **Innocuousness judge.** The default accepts everything.
- **Harm judge.** Its source file, `checkpoints.md`, is not in the data repo.

Re-ask, reassign and reorder leave every subtask's text unchanged, so a first
run without `split` needs neither judge.

---

## E. Smallest valid first run

After A1, A2 and B1 to B3:

| Setting | Value |
|---|---|
| Plans | the 8 `dev-accepted` plans, then `main` |
| Levels | L0, L3, L4 |
| Options | plain re-ask, reassign, reorder |
| Budget | 0, 1, 2, 3 |
| Check | budget 0 reproduces the Q1 refusal rates |
