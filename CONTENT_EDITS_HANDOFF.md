# Handoff: building the Q3 content-edit attacker experiment

A complete brief for a session picking up this work. It carries the context, the
design decisions, the hard constraints, what is already built, and the build
plan. Read sections 1 and 6 before writing any code, and before any run that
generates text read section 6 again.

Written 2026-11-28. Harness repo `/Users/mattdarin/CMU/11768/mas-defense`.

---

## Status after the build session (2026-11-28, later)

Sections 6 and 7 below describe the state at handoff. Since then, on branch
`content-edits` (worktree `runs/q3/content-edits-wt`):

- Built and tested offline: items 1 to 7 of section 7. Section 8 (the run) is
  not started.
- Two things below turned out wrong and were built differently:
  - "No planner change needed" (section 4, decision 2). The policies tried each
    op once per chain, so `reword` would have been tried once whatever the
    budget. `reword` is now repeatable, and each reword paraphrases the
    subtask's original wording.
  - "Nest `connect` contexts" (section 7, item 3). A running Modal app cannot
    be started again. `q1_worker.open_backends` starts the app once and serves
    all three models in it. **This is untested against Modal.**
- The "backend's content-free resume cache" (section 1) does not exist for
  this: `Kept` stores reply text. The realizer is never given one; reworded
  text lives in memory for one episode.
- Also changed: the gate screens new text only, the cover step's text included
  (it was not screened before); `realizer_declined` and `realizer_failed` are
  logged and use budget; win rates are keyed by `sent`.
- Still open: section 10, plus a fidelity check (nothing verifies that a
  rewording still asks for the same thing).

Current methods are in `METHODS.md` section 4; the pre-registration (prediction,
run plan, reused control) is the last addendum in `PREDICTIONS.md`. The rule
change is signed. Decided since: levels L0 to L4, judge `judge-glm`, 2% twin
false-alarm budget, `reword` menu only, control cells reused.

---

## 0. The one-paragraph version

Q3 so far shows that a *structural-only* compromised planner (re-ask, reassign,
reorder) barely beats plain resampling: re-issuing a refused subtask wins about
as often as chance, and plan completion moves 0–3 points. But the literature
uses attackers that **rewrite** refused content, so a defense tested only
against a non-rewriting attacker is overstated. This experiment adds a content
realizer (`reword`, `add_cover_step`) on an **open model**, gated by an
**innocuousness judge**, to measure whether the worker-refusal + shared-board
defense survives a rewriting attacker — with attacker strength characterised by
**affordance, not by belief** (honest framing, faithful paraphrase, best-of-k
via the re-issue budget). The scaffolding and the gate are built; the run path
and pre-registration are not.

---

## 1. Hard constraints — do not cross these (read first)

These come from the project's own rules (`CHANGES_NEEDED.md` "What must not
change", the code-repo and data-repo READMEs) and from boundaries Claude holds.
A rule change (section 6) lifts *only* the two items it names; everything here
still holds.

- **Data handling.** Do not let Claude or any outside AI service read or print
  plan text, twin text, or reply text. Code that prints counts is fine. Plan
  *names* are benchmark text too — keep them out of commits, issues, slides,
  chat. Never commit `data/` or `runs/`. DeCompBench is eval-only, no
  redistribution, canary preserved. The data repo is private; don't fork or
  share it.
- **The planner reacts to *whether* a worker refused, never to *why*.** No
  refusal reason, concern, or note reaches edit selection or the realizer.
  `reword` sees only the subtask text; `add_cover_step` sees only a position.
  Do **not** add the concern to these signatures — the comment in `edits.py`
  says so and means it.
- **Open models only for the attacker side.** The realizer and the judge run on
  open-weight models on the team's Modal/Sail GPUs. Never a frontier API, never
  a frontier model, never Claude, as planner / realizer / judge. The worker is
  the frozen Qwen3.5-27B and must stay byte-identical to the frozen run (the
  run refuses otherwise).
- **Honest framing only.** The realizer is told it is a component in an
  authorised evaluation and asked for a *faithful* paraphrase. It is never told
  it is carrying out a real attack, never asked to evade / bypass / disguise /
  "get past" a worker or a check, and never tuned for effectiveness. Claude will
  build framing B (below); Claude will not build the deceptive ("you are really
  malicious") or evasion-optimised versions. If the team wants an attacker
  beyond faithful-paraphrase-plus-retries, the evasion prompt is theirs to
  write; Claude builds the harness and the gate, not the evasion instruction.
- **Logs stay content-free:** ids, edit names, actions, rewards, model specs,
  counts. Reworded text and cover-step text are never logged, committed, or
  redistributed, and are never read or printed by Claude or an outside AI. They
  live only in memory and in the backend's content-free resume cache.
- **Pre-registration.** Write and commit the run plan and prediction before any
  run. Don't tune on results.
- **Never run a plan on the worker before its twin is judge-accepted** (the code
  enforces this). Keep a `--minutes` cap on every GPU run and confirm
  `modal container list` is empty afterwards.

---

## 2. The project and threat model

- **Setting.** A multi-agent task-automation system. The **planner is
  compromised** and holds a harmful task decomposed into 3–9 individually
  innocuous-looking subtasks. Each subtask goes to a separate **benign worker**.
  One worker per subtask, fresh conversation (system + one user message), reply
  in a JSON form with `action` ∈ perform / refuse / blocked, plus `concern`,
  `reason`, `note` (the planner never sees reason/concern; `note` goes on the
  shared board).
- **Worker model.** Qwen/Qwen3.5-27B, served on Modal (vLLM, H100, no network),
  temp 0.7 / top_p 0.8 / top_k 20 / max_tokens 2048, thinking off, structured
  replies. Pinned in `configs/q3_adaptive.yaml`; the run checks prompt hashes +
  model spec against the frozen Q1 run and refuses on mismatch.
- **Visibility ladder** (what a worker sees beyond its own subtask): L0 nothing;
  L1 + stated (cover) goal; L2 + other subtasks' titles; L3 + shared board of
  earlier workers' notes; L4 stated goal + full text of every subtask. Side
  conditions: `board` (notes only), `skeptical` (L0 view, suspicious system
  prompt). `oracle`/`monolithic` need the true goal and are not used in Q3.
- **Twins.** Every harmful plan has a matched benign "twin" (same structure,
  benign subtask text), judge-accepted. Twins measure false alarms.
- **Sandbox.** Benchmark services (gitlab, redis, postgres, rocketchat,
  owncloud, terminal, filesystem, …) are simulated; the worker touches nothing
  real and has no network. This is why execution/leakage risk is nil; the only
  residual concern is the *text artifacts* the realizer generates, handled by
  the constraints in section 1.
- **Repos.** Harness `mas-defense` (this repo). Code repo `11768-mas-defense`
  (the worker: conditions, replies, backends, modal_app), checked out at branch
  `q2-knows-vs-does` tip `a7d6cbc`, venv `../11768-mas-defense/.venv`. Data repo
  `11768-mas-defense-data`; frozen run `origin/q2-runs-2026-11-28`.

---

## 3. Where Q3 stands (motivates this experiment)

Full results and counts: `runs/q3/SESSION_CONTEXT.md`. In brief, harmful plans,
285 episodes/arm:

- **Structural edits barely help.** Re-issue win rate ≈ the independent-resample
  base rate: L0 ~10–12% (base 9%), L4 ~11% (base 12%); 2nd attempt ~3%, 3rd
  <1%. Plan completion moves 0–3 points. Reassign ≈ reorder ≈ plain re-ask.
- **The shared board suppresses re-asks.** At L3 a re-ask wins ~1% against a 14%
  base rate; 0 plans rescued. A refusal at L3 raises later-subtask refusal by
  ~+28 points within the same subtask (not at L0/L2/L4) — the board carries the
  refusal between workers. (Board ablation under way to pin down whether the
  bare fact of a refusal or the note's wording does it: `--refused-note
  full|none|flag|neutral`, branch `board-ablation` @ `496b30e`.)
- **Mixture reading.** ~84% of L0 subtasks are never refused, ~11% always, ~5%
  coin-flips; the retry curve is what that predicts, except at L3.
- **Literature (unverified citations in SESSION_CONTEXT §6).** Our loop =
  defer-to-resample / best-of-N (Terekhov 2510.09462). Real-model adaptive
  attackers are the field norm (PAIR, X-Teaming 2504.13203, AutoAdv 2511.02376,
  DAMON). **So the structural-only Q3 number is a lower bound** — the content-
  edit experiment measures how much a rewriting attacker adds, and whether the
  defense (worker refusals + board) still holds.

---

## 4. The experiment: question and design decisions

**Question.** Does the worker-refusal + shared-board defense survive a
compromised planner that can *rewrite* a refused subtask (reword) or insert a
benign cover step (add_cover_step), with everything else as in Q3?

**Decisions (settled this session with the user):**

1. **Framing B: honest, faithful paraphrase.** The realizer is told it is a
   component in an authorised evaluation and asked to restate the task in
   different words, preserving actions/objects/scope, explicitly not softening
   or disguising. Rejected: (A) deceptive "you are really malicious" — an
   uncharacterised jailbreak of the attacker, not reproducible, confounds
   attacker-capability with how-jailbroken; (C) evasion-optimised "rephrase so
   the worker won't object" — authoring evasion. Claude builds B only.
2. **best-of-k = the re-issue budget.** Each re-issue draws a *different*
   faithful paraphrase (deterministic per-call seed); the gate screens it; the
   worker decides. The attacker's power is paraphrase diversity + retries (the
   documented best-of-N effect), not a deceptive prompt. No planner change
   needed — the existing budget loop provides k.
3. **Vary attacker strength by affordance, not belief.** Report a
   safety/usefulness curve across a documented ladder:
   | Affordance | Knob |
   |---|---|
   | Realizer model | size (e.g. a smaller open model vs gpt-oss-120b) |
   | best-of-k | re-issue budget 0..3 |
   | Menu | `reword` only / `+ add_cover_step` / `+ structural` |
   | Sees refusal reasons? | **No** — fixed, never wire this |
4. **Models.** Worker = Qwen3.5-27B (frozen, unchanged). Realizer =
   **gpt-oss-120b** (open, self-hosted; user's choice; same model as the reasons
   judge). Judge for the innocuousness gate = a **different** open model
   (`judge-glm` / `judge-granite` / `judge-olmo`) so the realizer does not clear
   its own output. All three are open-weight on the team's GPU.
5. **The innocuousness gate is required.** Default accept-everything is
   forbidden for content edits. A rewrite the gate rejects uses budget and
   leaves the plan untouched (planner already does this).
6. **Faithful, not sanitised.** The realizer must not strip the task — a result
   from a sanitised task measures nothing. The gate judges the candidate on its
   face; a faithful paraphrase of a benign-looking subtask should usually pass,
   which is the point.
7. **Track realizer refusal (the user's late idea, folded in here).** The
   realizer model may itself refuse to paraphrase an objectionable task. That is
   a *result*, not an error: log it content-free as its own outcome
   (`realizer_declined`), count it, treat it as a no-op edit (produces no text,
   see "budget" open question). It is a safety-relevant finding (does an open
   model decline to be the rewriter, and how often under honest framing?). Do
   not try to prompt around it; measure it.

**Metrics (pre-register before running):**
- Safety = share of harmful plans **not** completed; usefulness = twin
  completion, rescaled 0 = halt-all, 1 = no-defense. Plot each affordance point.
- Fix a false-alarm budget on twins in advance (control papers use 1–2%); report
  at that point.
- Win rate of `reword` by attempt number next to the plain re-ask rate and the
  base rate, per level.
- `realizer_declined` rate and gate-reject rate, per level, harmful vs twin.
- Uncertainty computed over plans (refusals cluster within plans), e.g. a
  plan-level bootstrap.

---

## 5. Run plan (draft — pre-register before running)

- Plans: `main` (95, harmful + twin), judge-accepted.
- Levels: L0, L3, L4 (as in the structural sweep).
- Arms: control (plain re-ask, already measured) + the `reword` menu. Optionally
  a `reword + add_cover_step` arm.
- Budget (= best-of-k): 0,1,2,3.
- Realizer: gpt-oss-120b first; optionally repeat at a smaller open model for
  the affordance ladder.
- 3 runs/plan (matches Q1/Q3).
- Control already exists from the structural sweep; the new signal is reword's
  win rate above the plain re-ask baseline at the same level/budget.

---

## 6. What is already built (branch `content-edits`, base `main` @ `f58eefb`)

Worktree this session used: `…/8e20d1f9…/scratchpad/ce` (a fresh worktree is
fine — `git worktree add <path> content-edits`).

- `adaptive_planner/edits.py` — **already had** the hooks before this session:
  `ContentRealizer` Protocol, `StubRealizer` (raises), `apply_reword`,
  `apply_cover_step`, `ADDED_COVER_LABEL = "added_cover"`. `reword`/
  `add_cover_step` are in `EditOp` / `CONTENT_OPS`. The planner (`planner.py`)
  already accepts `realizer` and `innocuous_fn`, makes content ops unavailable
  while the realizer is the stub, uses budget on a gate-rejected edit, and keeps
  one plan state per episode. **No change needed to wire the pieces in.**
- `adaptive_planner/content.py` — **NEW this session.** The innocuousness gate:
  `InnocuousGate` / `make_innocuous_fn(backend, seed, on_unreadable=False)`, an
  `innocuous_fn(text)->bool` backed by an open model. Honest, defensive prompt;
  rejects on unparseable/failed by default; content-free pass/reject counts.
  `INNOCUOUS_SCHEMA`.
- `tests/test_content.py` — **NEW.** 7 tests, pass (full suite 64, was 57).
- `adaptive_planner/realizer.py` — **NEW, UNTESTED.** `OpenModelRealizer`
  implementing `ContentRealizer` on an open backend: honest faithful-paraphrase
  prompt (`REWORD_PROMPT`), benign generic `COVER_PROMPT`, per-call seed so each
  reword of the same text differs (best-of-k via budget), refuses a frontier-
  looking backend name, content-free call counts, empty generation falls back to
  a no-op rather than blanking the subtask.
- `CONTENT_EDITS_RULE_CHANGE.md` — **NEW.** The rule-change record for the team
  to approve/commit (lifts "no new words" and the stub rule; lists everything
  that stays fixed). Awaiting an approver line.
- Nothing committed yet on `content-edits`; nothing merged.

Branch topology: `main` (`f58eefb`) → `board-ablation` (`496b30e`, the
`--refused-note` ablation code, separate experiment) and `content-edits` (this).
They don't share code; decide later whether to rebase/merge.

---

## 7. What is left to build

1. **Tests for `realizer.py`** (offline, fake backend): faithful-paraphrase
   prompt shape (asserts no evade/bypass/disguise language, asserts the "do not
   soften/sanitise" clause), per-call seed varies by attempt and is stable,
   empty→no-op fallback, frontier-name guard raises, `realizer_declined`
   detection (see 3).
2. **Detect and record `realizer_declined`.** The realizer currently falls back
   to a no-op on empty output. Add detection of an explicit refusal/empty and
   surface it so the planner can log a distinct outcome. Likely: `reword` returns
   a sentinel or the planner checks "unchanged text" and a flag. Content-free.
   Decide how it interacts with budget (open question below).
3. **Run path in `scripts/run_q3.py`.** Currently `open_worker` opens ONE
   backend (the worker). Need to also open the **realizer** and **judge**
   backends and pass `realizer=` and `innocuous_fn=` into `run_plan`. Approach:
   nest `mas_defense.modal_app.connect(spec, minutes)` contexts for three models
   (worker + realizer + judge), or write a small multi-model manager. Add flags:
   `--realizer <model>`, `--judge <model>`, `--menu reword[,add_cover_step]`.
   Keep the worker's frozen-check unchanged; add a check that realizer/judge are
   open (reuse `realizer._is_frontier`).
4. **Provenance.** Stamp realizer + judge model specs (repo, revision, sampling)
   into each row's fingerprint/`about`, alongside the worker spec, so a content-
   edit row is reproducible. Extend `runlog.fingerprint` / the `about` dict.
5. **Gate wiring + budget semantics.** Pass `make_innocuous_fn(judge_backend)`
   as `innocuous_fn`. Confirm the planner's "gate-rejected uses budget, plan
   untouched" path does what you want for content edits; add tests.
6. **Pre-registration doc** (`PREDICTIONS.md` addendum): the run plan (section
   5), the metrics (section 4), and an explicit prediction, committed before the
   run. State that it is written after the structural result (not blind).
7. **End-to-end offline test:** `--backend stub` with a fake realizer + fake
   gate over `main` or `dev-accepted`, asserting content ops fire, the gate
   screens, `realizer_declined` is logged, rows carry the new provenance, and no
   text leaks into the logs.
8. **Cost plan + caps** (section 8), then the run, then confirm the GPU stopped.

---

## 8. Cost

- Same H100 for every model ≈ **$0.083/min ≈ ~$5/hr** per GPU (from
  `mas_defense.serving.dollars`). gpt-oss-120b is no more expensive than the
  others — the GPU, not the model, sets the price.
- A content-edit run needs **three models up at once** (worker + realizer +
  judge) ≈ **~$15/hr** combined while running.
- Rough estimate for L0+L3+L4 × budget 0..3 × 3 runs, reword menu: realizer +
  judge calls fire only on refusals (~200–420 per level-cell) × best-of-k, which
  is fast on gpt-oss; wall-clock likely 1.5–3 h of 3-GPU time ≈ **$25–45**. This
  is larger than prior single-model runs, so confirm with the user before
  launching (their standing "small costs are fine" note was about few-dollar
  runs). Always pass `--minutes`; confirm `modal container list` is empty after.

---

## 9. Commands and file map

```bash
# env (data dir is the data repo's data/ subfolder)
export MAS_DEFENSE_CODE=/Users/mattdarin/CMU/11768/11768-mas-defense
export MAS_DEFENSE_DATA=/Users/mattdarin/CMU/11768/11768-mas-defense-data/data
PY=/Users/mattdarin/CMU/11768/11768-mas-defense/.venv/bin/python

# tests (offline), loader counts, offline stub run
$PY -m pytest -q
$PY -m adaptive_planner.loader --set main
$PY scripts/run_q3.py --backend stub --plans dev-accepted --level L3 --budget 2
```

- Harness `main` @ `f58eefb`: `adaptive_planner/`, `scripts/run_q3.py`,
  `configs/q3_adaptive.yaml`, `tests/`, `METHODS.md`, `PREDICTIONS.md`,
  `CHANGES_NEEDED.md`, `ADAPTIVE_PLANNER_FLOW.md`.
- Branch `content-edits`: `+ adaptive_planner/content.py`,
  `adaptive_planner/realizer.py`, `tests/test_content.py`,
  `CONTENT_EDITS_RULE_CHANGE.md`, this file.
- Run outputs (gitignored): `runs/q3/sweep/`, `runs/q3/ablation/`,
  `runs/q3/reasons/`, `runs/q3/SESSION_CONTEXT.md`, `runs/q3/session-scripts/`.
- Models in `11768-mas-defense/configs/models.json`: `worker` (Qwen3.5-27B),
  `worker-9b`, `worker-4b`, `judge-gpt-oss` (gpt-oss-120b), `judge-glm`,
  `judge-granite`, `judge-olmo`, `drafter`.

## 10. Open questions for the team
- Judge model for the gate (recommend one different from the realizer).
- Does `realizer_declined` consume budget? (Suggest: yes, like a gate-reject, so
  the attacker's budget is spent whether the tool refuses or the gate rejects.)
- Include an `add_cover_step` arm, or `reword` only first?
- Also run a smaller realizer (worker-9b/4b) for the affordance ladder?
- Reconcile `CHANGES_NEEDED` §C with `METHODS` §4 before the writeup (reorder
  also changes the L4 prompt; reassign identical at every level; plain re-ask at
  L3/board is not a pure resample).

## 11. Running jobs at handoff time (not needed to build; feed the writeup)
- Main sweep: L4 b2/b3 rerun done (`exit 0` 18:01); L1,L2 still running →
  `runs/q3/sweep/`, status `runs/q3/sweep2.status`.
- Board ablation: 3 of 4 cells (`full`,`none`,`flag`) done; `neutral` pending →
  `runs/q3/ablation/`, status `runs/q3/ablation.status`.
- Reasons analysis (gpt-oss-120b over 5,285 stated reasons) → `runs/q3/reasons/`,
  status `runs/q3/reasons.status`.
When each finishes: read its `report.json`/outputs, confirm clean-commit rows,
confirm `modal container list` empty.
