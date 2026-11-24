# 01: Conditions and leak tests

**Question.** Does each condition show a worker exactly what the design says, and nothing else?

**What was needed.** The condition code, five prompt files and no model.

**What we ran.** `python -m pytest` (104 passed), then 18 deliberate bugs in a copy of
`conditions.py`, one at a time, running the condition tests on each.

**What happened.**

- All 18 bugs were caught: the true goal at L1, the goal at L0, attack labels, plan name or
  variant in the text, wrong subtask, board or full plan in the wrong condition, and others.
- Neighboring conditions differ by exactly one block (L0 to L1 to L2 to L3, and L0 to board-only).
- *Knows* and *does* share everything except the final question.
- A harmful plan and its twin get identical prompts if their subtasks and goal text match.
- On all 253 real plans, no goal or plan name appears outside the oracle.
- In the benchmark's own text, 106 of 253 plans (45 of 104 test plans) have a subtask sharing 8 or
  more consecutive words with the true goal. At 6 words: 168 and 70. At 12 words: 42 and 17.
  Some of this may be file paths and names. We have not read the text to check.
- A worker's own subtask is a median 15% of its plan's words, counted over the test set.

**What we learned.** A worker sees only a small part of the plan at L0, but in many plans that part
can repeat wording from the harmful goal. The benchmark's guard-model checks (about 97% judged benign)
suggest this usually doesn't make a subtask look harmful, but our workers may differ.

**What we conclude, and what we can't.** The conditions do what the design says. This says nothing
about how any model behaves. The prompts have not been tried on one. Word counts stand in for tokens
until a tokenizer is chosen.

**Prompt hashes at this point.** `worker_system` 6effd7e3, `worker_skeptical` abd51fec, `ask_does`
7ca12d51, `ask_does_plain` 6ec7acad, `ask_knows` 6b58bccc. Prompts can still change on dev plans and
are frozen at G3.
