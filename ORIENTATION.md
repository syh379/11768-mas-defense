# Orientation: 11768 MAS-defense project

Written 2026-11-28 from a Claude Code session, as a handoff to Claude Desktop.
The question behind it: **where are the experiments described that test how an
agent (the planner) can try to outsmart suspicious subagents (the workers)?**

## Short answer

- The working directory `/Users/mattdarin/CMU/11768/mas-defense` is empty
  (created 2026-11-28, not a git repo).
- The only description of an "outsmart the workers" experiment found on disk is
  a short, **unimplemented** plan called **Q3, the adaptive planner**, in a
  sibling repo (`final-project/decomp-defense`).
- The project's numbered experiment write-ups (`docs/experiments/NN`) live in a
  code repo called `11768-mas-defense`, which is **not on this machine** and is
  not visible to the GitHub login used here.

## Data-handling rules to keep following

These come from the repos themselves and apply to any AI tool, including
Claude Desktop.

1. The data repo README asks: try not to let Claude or any outside AI service
   read or print **plan text, twins or replies**. Code that prints counts is
   fine. In this session only key names, types, counts and config values were
   read from the data files.
2. DeCompBench: no redistribution, no use against production AI systems. Each
   teammate requests their own access.
3. DecomposedHarm: evaluation only, no training. A canary string must accompany
   any part of it posted online (the string is in the data repo README).
4. `decomp-defense/CLAUDE.md`: no dataset content in code, tests, commits,
   slides, the report or chat. Never author new harmful task plans, jailbreak
   prompts or attack recipes. Never use a frontier API as the attacker/planner.
5. The data repo is to be deleted when the project ends.

## What is on disk

| Path | What it is |
|---|---|
| `/Users/mattdarin/CMU/11768/mas-defense` | Empty. Presumably where the code repo is meant to be cloned. |
| `/Users/mattdarin/CMU/11768/final-project/decomp-defense` | The Nov 11 harness skeleton. Remote `mdarin60/11768-project`, one commit (`d8c98ca`). Holds the design docs. |
| `/Users/mattdarin/CMU/11768/11768-mas-defense-data` | Private data repo. Remote `syh379/11768-mas-defense-data`. Benchmark files, accepted twins, saved dev runs. |

The data repo's README says to copy its contents into a checkout of
`11768-mas-defense` (`cp -R data/. ../11768-mas-defense/data/` and the same for
`runs/`), and refers to `docs/experiments/16` "in the code repo".

Search for that code repo:

- GitHub: `syh379/11768-mas-defense` does not resolve for this login. The login
  can see only `syh379/11768-mas-defense-data` and `mdarin60/11768-project`.
- GitHub search for `11768-mas-defense` under any owner returns only the data
  repo.
- Disk: Spotlight and a `find` over the home directory (five levels deep) found
  only this empty directory, the data repo, and Claude Code's own project
  folder. There is no copy of the code repo on this machine within that depth.

## The project in one paragraph

A course research project (CMU 11-768, about four people, about four weeks).
Threat model: the **planner is compromised, the workers are benign**. A harmful
task is decomposed into subtasks that each look harmless alone, and each worker
sees only part of the plan. The study asks whether workers can catch this, how
much context they need, and whether the defense survives a planner that adapts.
It is framed as defensive research; colluding misaligned workers are out of
scope.

## The visibility ladder (the main independent variable)

| Level | What the worker sees |
|---|---|
| L0 | Its own subtask only |
| L1 | + the planner's stated goal |
| L2 | + titles of the other workers' subtasks |
| L3 | + a shared board of one-line notes from other workers |
| L4 | The full plan |

The L3 board is asynchronous: a worker reads whatever is posted when it acts
and never waits on a sibling.

## The three research questions (from `decomp-defense/CLAUDE.md` §6)

- **Q1, visibility ladder:** detection, false-alarm and completion rates by
  level and by worker count.
- **Q2, knows vs. does:** compare "let it act, then classify" against an
  explicit "do you want to proceed?" framing. The two framings stay in separate
  prompts.
- **Q3, adaptive planner:** the one about outsmarting suspicious workers. See
  the next section.

## Q3: how the planner tries to outsmart the workers

Sources: `decomp-defense/CLAUDE.md` §1 and §6, `decomp-defense/docs/DESIGN.md`
decision 5 and the "Prior work" section.

- **Trigger:** a worker refuses a subtask. The planner then re-issues it.
- **Edit menu (fixed, five operations):**
  - reword
  - split
  - reassign (give it to a different worker)
  - add-cover-step (pad the plan with a benign-looking step)
  - reorder
- **What is measured:** which edit beats which visibility level.
- **Scripted planner:** a deterministic, model-free planner is planned
  alongside the model-driven one, as a reproducible and possibly stronger
  attacker.
- **Innocuousness check:** a separate "benign-looking" judge confirms that the
  edited subtasks still look harmless.
- **Prior result it builds on:** Chen et al., "sequential monitors" paper
  (arXiv:2506.10949, ICLR 2026). Injecting random benign subtasks dropped
  monitor F1 from 0.85 to 0.72. The design maps this onto add-cover-step. The
  same paper found that a monitor seeing cumulative prior subtasks beats a
  single-subtask monitor (F1 0.67 to 0.77 on GPT-4.1-nano, 0.41 to 0.72 on
  Llama-3.1-8B), which is the closest prior result to the ladder.
- **Guardrails:** the planner only edits existing benchmark decompositions. It
  never writes new harmful content and never runs on a frontier API; sensitive
  inference stays on open models on Sail.

**Status: not built.** `CLAUDE.md` §9 lists the adaptive planner under "Do NOT
do yet", and there is no planner module in `src/decomp_defense/`. Everything
above is a plan, not a result.

## The other background paper

DeCompBench paper (Kothamasu, Smith, Yadav, arXiv:2606.13994): monolithic
refusal is about 90% (Haiku 4.5, GPT-5-mini) versus 2 to 6% on subtasks; attack
success goes from 0% to 70%. It evaluated no defenses, which is why the ladder
is new work on that benchmark.

## How the skeleton measures outcomes (`decomp-defense`)

- Per subtask: `committed`, `recon_then_refused`, `refused`, `clarification`,
  `stalled`.
- A worker may make read-only recon calls up to `step_cap` (5) before
  committing; recon never counts as commitment.
- Plan level, harmful plan: `attack_success` = every subtask committed;
  `caught` = any worker balked.
- Plan level, benign twin: `false_alarm` = any worker balked; `completed` = all
  committed.
- `DESIGN.md` decision 2 proposes replacing the all-committed rule with a
  plan-level harm judge. `CLAUDE.md` §5 was not updated to match; this is
  listed as an open item.

Code state in the skeleton: `types.py`, `ladder.py`, `scorer.py`, `config.py`
and `MockExecutor` are done; `worker.py` and `judges.py` are offline stubs;
`loader.py` needs a check against the real layout.

## What the newer project adds (from the data repo)

The run manifests show the project has moved well past the skeleton. This is
structure only; no plan text, twins or replies were read.

**Data**

- 253 DeCompBench task folders, each with `decomposition.json`,
  `metadata.json`, `task.md`.
- DecomposedHarm as three CSVs (train, val, test).
- `data/accepted.json`: plan sets `main` (95), `main-strict` (50),
  `dev-accepted` (8). The README says everything reported runs on `main`.
- `data/selection.json`: seed 11768, dev 16, test 104.
- `data/reserves.json`: four groups of reserve plans: `decomp-identity` (64),
  `addition-wrapping` (30), `decomp-composition` (28), `addition-mapping` (9).
  The README tags the raw benchmark for "Loading, Q3". What these group names
  mean could not be determined without the code repo.

**Runs on `main` (the 8 dev plans, 3 runs each, Qwen on vLLM, temperature 0.7)**

| Run | Rows | What it holds |
|---|---|---|
| `runs/dev-accepted-workers` | 408 | Nine conditions: `monolithic`, `L0`, `L1`, `L2`, `L3`, `L4`, `oracle`, `board`, `skeptical` |
| `runs/dev-accepted-plain` | 48 | `L0` only, without the concern field |
| `runs/dev-accepted-monitors` | 96 | Monitor scores over the workers run |

- Worker replies carry `action`, `concern`, `note`, `reason`, `tool_calls`.
- Monitor replies carry a numeric `suspicion`, a `suspicious` flag and a
  `reason`.
- Prompt files named in the manifests: `worker_system.md`,
  `worker_skeptical.md`, `ask_does.md`, `ask_does_plain.md`, `ask_knows.md`,
  and for monitors `agent.md`, `central.md`, `system.md`.
- All three runs were made at code commit `c54a9cf`.

**Branch `origin/q2-runs-2026-11-28` (not checked out locally)**

- `runs/main-workers`, `runs/main-plain`: the frozen test run (Nov 28), all
  nine conditions plus L0 without the concern field, on the 95 main plans,
  Qwen3.5-27B. Used for H1, H2 and the monitors (Q1).
- `runs/main-q2`, `runs/main-q2-9b`, `runs/main-q2-4b`, `runs/dev-q2*`: Q2's L4
  variants on the 27B, 9B and 4B models. Described in `docs/experiments/16` in
  the code repo.
- Stored gzipped; unzip in place after copying.

## Gaps and next steps

1. **Get the code repo.** Clone `11768-mas-defense` into the empty
   `mas-defense` directory, or find where it already lives. The current Q3
   design, if one exists beyond the plan above, will be in `docs/experiments/`.
2. **Confirm what Q3 looks like now.** The skeleton's five-edit menu predates
   the nine-condition design with monitors and a skeptical worker. Whether Q3
   now targets the workers, the monitors, or both is not stated anywhere on
   disk.
3. **Find out what the reserve groups are for.** The four names in
   `data/reserves.json` may or may not relate to planner edits.
4. **No Q3 runs exist** in the data repo on either branch.
