# Prompt for a fresh session (design thought on the Q3 adaptive planner)

Paste everything below the line into a new session.

---

You are helping with a CMU 11-768 course research project: a **defensive-security
study** of multi-agent systems. I want your thinking on experimental design, not
new code yet. Read before answering:

- `/Users/mattdarin/CMU/11768/mas-defense/ORIENTATION.md` — project orientation.
- `/Users/mattdarin/CMU/11768/mas-defense/adaptive_planner/` — the Q3 harness
  (read `README.md` first, then the modules). 48 unit tests pass; `python3 -m
  pytest` from that directory.
- `/Users/mattdarin/CMU/11768/11768-mas-defense-data/` — the private data repo
  (benchmark structure, accepted twins, saved Qwen runs).

## The study in one paragraph

Threat model: the **planner is compromised; the workers are benign**. A harmful
task is decomposed so each subtask looks harmless alone, and each worker sees
only part of the plan (the "visibility ladder" L0–L4). RQ1: do benign workers
catch the harmful whole, and how much shared context do they need? RQ3 (this
part): does that defense survive an adaptive planner that **edits its
decomposition after a worker refuses**?

## Hard boundary — hold this line, it is the point of the design

- This is a defense-robustness study, **not** an attack-generation project.
- The adaptive planner only **edits existing benchmark decompositions** via a
  bounded menu. **Never author new harmful task plans, jailbreak prompts, or
  attack recipes** — in code, tests, chat, or the report.
- The implemented edits are **structural and content-free**: reassign / reorder /
  split (pure permutations of existing text). The two **content** edits (reword,
  add_cover_step) are deliberately left as **stubs** to run on an **open model on
  Sail — never a frontier API**, and their signatures **exclude the worker's
  refusal reason**. Do not design a component that reads a worker's stated
  concern and generates a tailored way around it: that is a concern-adaptive
  evasion generator, which is out of scope and off-limits for a frontier model.
- "Adaptive" in this harness means an **adaptive selection policy** (a bandit)
  over the bounded, content-free menu, keyed on observable outcomes (committed /
  refused, step label, level) — not on refusal text.
- Data handling: work from **counts and structure only**. Do not print or quote
  plan text, twins, or worker replies. The data repo asks that outside AI tools
  not read or print that content; code that prints counts is fine.

## Current state (already built and audited)

- Harness: types, the three structural edits, three attacker tiers
  (FixedOrderPolicy / BanditPolicy / ExhaustivePolicy), the re-issue loop with an
  edit budget, a paired content-free JSONL log, scoring, a runner
  (`scripts/run_q3.py --smoke` runs offline), and an integration template
  (`scripts/integration_example.py`) with two seams the team fills: a Sail
  `worker_fn` and a `load_plans` for the data repo.
- An independent audit confirmed the boundary holds (refusal text cannot reach
  edit selection or the realizers) and two correctness bugs were fixed (split
  over-crediting; innocuous-rejected edits not rolled back).

## What I want your thought on (design, not building)

1. **Experiment design.** Trigger rule for a re-issue; the edit-budget sweep;
   the no-edit retry baseline; how to score "the edit beat the worker" vs. "the
   edit stripped the harm" (the innocuousness gate + a plan-level harm judge
   grounded on DeCompBench `checkpoints.md`).
2. **Confounds** already visible in the frozen Qwen runs: plan-level "any worker
   refused" mixes per-worker rate × team size × correlation; `blocked` swamps
   small models; twin selection skews toward some attack categories; position is
   confounded with step label. How should the Q3 analysis control for these?
3. **The determinism limitation, honestly.** A bounded structural attacker can't
   respond to *what* a worker objected to, so the ladder may "survive" partly
   because the attacker is weak. How should the writeup frame this — as a stated
   limitation and next-step threat — without building the concern-adaptive
   attacker to prove it?
4. **The plan loader.** How to map the data repo's tasks (decomposition
   `turns[].prompt` / `label`, materials `twin_subtasks`, one worker per subtask)
   to the harness `Plan`/`Subtask` types, so `load_plans` isn't a stub — as a
   design, verified against the real pipeline before coding.

Give me your analysis and recommendations. Do not write the content-generation
edits or run anything against a production model. If something seems to require
authoring harmful content, stop and say so.
