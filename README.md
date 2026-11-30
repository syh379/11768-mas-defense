# adaptive_planner — Q3 harness

A bounded attacker for the MAS-defense study: measures whether the
visibility-ladder defense survives a planner that **edits its decomposition
after a worker refuses**. It is the measurement frame, not an attack generator.

## Results so far

![Attack success against the number of re-issues allowed, one panel per visibility level, for plain re-ask, structural edits and reword. The three lines stay within a few points of each other and of the no-re-issue point.](docs/figures/q3-attack-success.svg)

Editing a refused subtask did no better than simply asking again, at any
visibility level: structural edits match a plain re-ask, and rewording does
slightly worse because the open model asked to reword mostly declines.
**The findings, three figures, tables and caveats are in
[docs/q3-findings.md](docs/q3-findings.md).** Numbers are in `results/q3/`.

## What it does / does not do

- **Does:** structural edits over *existing* subtasks (reassign / reorder /
  split — pure permutations, no new words), an adaptive *selection* policy over
  that bounded menu, a plain re-ask control, the re-issue loop, the plan loader,
  scoring, and content-free JSONL logging.
- **Does not, by default:** generate content. `reword` and `add_cover_step` are
  **stubs** (`StubRealizer`) unless a run names them with `--menu`. Then their
  text comes from an **open model** served next to the worker
  (`adaptive_planner/realizer.py`), never a frontier API (project rule), and
  every new text passes a second open model (`adaptive_planner/content.py`)
  before a worker sees it. See `CONTENT_EDITS_RULE_CHANGE.md` and `METHODS.md`
  section 4. Their signatures exclude the worker's refusal reason on purpose,
  so this stays a defense-robustness study and does not become a
  concern-adaptive evasion generator.
- **Needs no API key for the tests or the offline runs.** With the default stub,
  the active menu is structural-only and nothing is generated.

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

## Real runs

The worker is the Q1/Q2 worker, unchanged. `adaptive_planner/q1_worker.py` takes
the system prompt, the per-level context, the reply form and the reply parser
from the `11768-mas-defense` code repo, and the model is the one that repo
serves on the team's Modal GPU (Qwen3.5-27B, no web address, no network).

Set up once:

1. Clone `11768-mas-defense` next to this folder (or set `$MAS_DEFENSE_CODE`)
   and check out the branch the frozen run was made from, `q2-knows-vs-does`.
2. In that clone, make its virtualenv with Modal, plus PyYAML for this harness:
   `python3 -m venv .venv && .venv/bin/pip install -e ".[serve,test]" pyyaml`
3. `.venv/bin/modal setup` once, with your own Modal account.

Run with that virtualenv's Python. Offline first, on the code repo's fake
replies, to see the whole path work on the real plans:

```bash
../11768-mas-defense/.venv/bin/python scripts/run_q3.py --backend stub --plans dev-accepted --level L3 --budget 2 --out runs/q3/stub.jsonl
```

Then the check that comes before anything else. It opens a GPU (about $4.39 an
hour at list price, about 11 minutes to start) for at most `--minutes`:

```bash
../11768-mas-defense/.venv/bin/python scripts/run_q3.py --backend worker --minutes 30 --plans main --level L0 --budget 0 --runs 3
```

The report's `q1_check` must pass at L0, L2 and L4 (it did on 2026-11-28; see
`CHANGES_NEEDED.md`). `--level` and `--budget` take lists, and a list runs in
one session so the model starts once:

```bash
../11768-mas-defense/.venv/bin/python scripts/run_q3.py --backend worker --minutes 60 --plans main --level L0,L2,L4 --budget 0 --runs 3 --threads 64 --report runs/q3/check-b0.report.json
```

Then sweep level and budget the same way. Use `--policy fixed` for sweeps: a
learning policy (`bandit`) has to take harmful plans one at a time, which is
slow on a real model. Each run writes the control arm and
the policy arm to one file, `runs/q3/<plans>-<level>-b<budget>.jsonl`.

A real run refuses to start unless:

- this folder and the code repo are at clean commits;
- the code repo's worker files hash to what the frozen Q1 run recorded, and the
  model settings are the same (pinned in `configs/q3_adaptive.yaml`);
- every twin in the plan set has been accepted.

To stop a run early, stop the Python process, then `modal app stop -y <app id>`,
then check that `modal container list` is empty.

Choices in the adapter, for the team to confirm:

- The first call for a subtask uses the frozen run's seed, so both arms start
  from the same replies and budget 0 repeats the frozen run's calls. A re-issue
  gets its own seed, different in each arm.
- On the shared board (L3, `board`) every finished worker call leaves its note,
  re-issues included. The planner cannot take a note back.
- `oracle` and `monolithic` are not available: they need the true goal, which
  this harness never loads.

Before adding `split` to `active_ops`, inject a real `innocuous_fn` (the "still
looks benign" judge) and, for plan-level credit, a `harm_fn` grounded on
DeCompBench `checkpoints.md`. The content edits run through
`OpenModelRealizer` on an open model, never a frontier API; keep the worker's
refusal reason out of their inputs.

## Runs on Modal with the laptop off

`scripts/modal_remote.py` runs `run_q3.py` (or `judge_saved.py`) inside a
function of the code repo's Modal app, started detached, so the run no longer
depends on the laptop that started it.

```bash
# fresh clones, so the provenance check sees a clean tree at a commit
git clone --branch harm-judge /path/to/mas-defense "$TMP/q3"
git clone /path/to/11768-mas-defense "$TMP/code"
# plans and goals into a private volume (delete it after the run)
modal volume create mas-defense-q3-data
modal volume put mas-defense-q3-data /path/to/11768-mas-defense-data/data /data
cd "$TMP/q3" && Q3_CLONE="$TMP/q3" CODE_CLONE="$TMP/code" modal run --detach scripts/modal_remote.py \
  --script run_q3.py --minutes 30 --log /out/NAME/run.log \
  --args "--backend worker --realizer judge-gpt-oss --judge judge-glm --menu reword --policy fixed --no-control --plans main --level L4 --budget 1 --runs 3 --threads 64 --minutes 30 --skip-existing --out /out/NAME/{plans}-{level}-b{budget}.jsonl --report /out/NAME/report.json"
modal volume get mas-defense-q3-out /NAME ./runs/q3/        # when it is done
```

One session per level, side by side, is the fast layout. For the length of the
run the plans are stored on Modal, not only passed through its memory: delete
`mas-defense-q3-data` and `mas-defense-q3-out` afterwards.

## A realizer served by Sail

`--realizer sail:kimi-k3.1-pro` (or another name in `configs/sail_models.json`)
has an open-weight model on Sail write the rewordings; the worker, the gate
and the harm judge stay on the team's GPU. Sail is a third party and sees the
text of each refused subtask, so:

1. `SAIL_RULE_CHANGE.md` must carry an approver. The run refuses otherwise.
2. The key owner makes a key at app.sailresearch.com and stores it themselves:
   `modal secret create sail-api SAIL_API_KEY=...` for a run on Modal, or
   `export SAIL_API_KEY=...` for a local one. The harness never stores it.
3. Launch as above with `Q3_SAIL=1` in the environment, which attaches the
   secret to the driver.

Sail's API takes no seed, so a `sail:` realizer's rewordings are not
reproducible call for call.

## Integrity & reproducibility

Every row carries the commit, whether the tree was clean, and the full settings:
policy, level, arm, seed, budget, menu, plan set, plan-order index, and which
worker it was (the code repo's commit, prompt hashes and model settings). A real
run refuses to start without a clean commit unless `--allow-dirty` is passed. Results are recorded as the runs
produce them and are **not** to be hand-edited; a number that can't be traced to
a logged `(git, config, seed)` doesn't go in the writeup.

## Layout

```
adaptive_planner/  types, edits, policy, planner, loader, worker, q1_worker, scoring, config, runlog
configs/           q3_adaptive.yaml
scripts/           run_q3.py
analysis/          q3_numbers.py (row files -> results/q3), plot_q3.py (results/q3 -> docs/figures)
results/q3/        rates, paired differences and re-issue outcomes; counts and rates only
docs/              q3-findings.md and its figures (pdf, png, svg)
tests/             synthetic, benign fixtures; one count-only check on the real data
```
