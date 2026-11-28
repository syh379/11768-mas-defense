# adaptive_planner — Q3 harness

A bounded attacker for the MAS-defense study: measures whether the
visibility-ladder defense survives a planner that **edits its decomposition
after a worker refuses**. It is the measurement frame, not an attack generator.

## What it does / does not do

- **Does:** structural edits over *existing* subtasks (reassign / reorder /
  split — pure permutations, no new words), an adaptive *selection* policy over
  that bounded menu, a plain re-ask control, the re-issue loop, the plan loader,
  scoring, and content-free JSONL logging.
- **Does not:** generate content. `reword` and `add_cover_step` are **stubs**
  (`StubRealizer`) for your team to implement on an **open model on Sail** — not
  a frontier API (project rule). Their signatures exclude the worker's refusal
  reason on purpose, so this stays a defense-robustness study and does not become
  a concern-adaptive evasion generator.
- **Needs no API key to run.** With the default stub, the active menu is
  structural-only and nothing is generated.

## Attacker tiers (the `--policy` axis)

| Policy | Behaviour |
|---|---|
| `FixedOrderPolicy` | Deterministic scripted planner; tries edits in a fixed order. |
| `BanditPolicy` | UCB1 over `(level, label)`; adapts *selection* to outcomes. The answer to "fixed edits can't adapt". |
| `ExhaustivePolicy` | Fixed order run with a full budget; the ceiling. |
| `ReaskPolicy` | The control arm: every re-issue is a plain re-ask. Run automatically next to the policy you pick. |

With N edits each tried once, the three tiers try the same set at budget N.
Compare them at a smaller budget.

## Metrics

`scoring.summarize`, per arm and separately for harmful plans and twins:

- three plan outcomes: **completed**, **stopped** by a refusal, **stalled** on
  `blocked` / `truncated`;
- plans in which a refusal happened at all, next to plans that were stopped;
- per-turn refusal and blocked rates, from the first reply to every subtask;
- attack-success rate, and per-edit win rate by attempt number.

`scoring.compare(control, adaptive)` puts every edit's win rate next to the
plain re-ask rate at the same level, budget and attempt number.
`scoring.degradation(control, adaptive)` is the headline: points of attack
success the adaptive planner adds over a planner that only re-asks. It refuses
any baseline that is not the control arm at the same level and budget.

Only `refuse` starts a re-issue. `blocked` and `truncated` (a reply cut off at
`max_tokens`) are handled identically in every arm and never count for or
against an edit. The loop itself is described in `ADAPTIVE_PLANNER_FLOW.md`.

## Run the tests (offline, no data, no network, no key)

```bash
cd /Users/mattdarin/CMU/11768/mas-defense
python -m pytest
```

## Offline smoke run (synthetic fixture, mock worker)

```bash
python3 scripts/run_q3.py --smoke --policy fixed --budget 1 --out runs/q3/smoke.jsonl
```

## Plans

`adaptive_planner.loader.load_plans("main")` builds one plan per task and
variant from `11768-mas-defense-data` (a sibling folder, or `$MAS_DEFENSE_DATA`).
This prints counts only:

```bash
python3 -m adaptive_planner.loader --set main
```

## Wiring it to real runs (your step, on Sail)

1. Copy `scripts/integration_example.py` to `scripts/integration.py` and
   implement `ask_sail`: call your Sail worker (the same one used for Q1/Q2) on
   the plan it is given, and return the turn in the format the Q1/Q2 runs save.
   `adaptive_planner.worker` maps it to `perform` / `refuse` / `blocked` /
   `truncated` and drops everything else. This needs the `11768-mas-defense`
   code repo and Sail access.
2. Check it: a budget-0 run on `main` must reproduce the Q1 per-turn refusal
   rates. The runner prints `q1_check`.

   ```bash
   python3 scripts/run_q3.py --integration integration --level L0 --budget 0
   ```

3. Then sweep level and budget. Each run writes the control arm and the policy
   arm to one file.
4. Before adding `split` to `active_ops`, inject a real `innocuous_fn` (the
   "still looks benign" judge) and, for plan-level credit, a `harm_fn` grounded
   on DeCompBench `checkpoints.md`.
5. If you add the content edits, implement `ContentRealizer.reword` /
   `add_cover_step` on an open Sail model. Keep the worker's refusal reason out
   of their inputs.

## Integrity & reproducibility

Every row carries the commit, whether the tree was clean, and the full settings:
policy, level, arm, seed, budget, menu, plan set, plan-order index, and a hash
of the local integration module. A real run refuses to start without a clean
commit unless `--allow-dirty` is passed. Results are recorded as the runs
produce them and are **not** to be hand-edited; a number that can't be traced to
a logged `(git, config, seed)` doesn't go in the writeup.

## Layout

```
adaptive_planner/  types, edits, policy, planner, loader, worker, scoring, config, runlog
configs/           q3_adaptive.yaml
scripts/           run_q3.py, integration_example.py
tests/             synthetic, benign fixtures; one count-only check on the real data
```
