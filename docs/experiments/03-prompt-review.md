# 03: Prompt review

**Question.** Do the prompts and the scoring measure what the design says, before any model is used?

**What was needed.** The five prompts, the scoring code and made-up examples. No model and no task text.

**What we ran.** Rendered prompts on a made-up plan, scored hand-written replies, and reworded a line in
`conditions.py` to see whether the saved hashes noticed.

**What happened, before the changes.**

- A worker refusing over a missing input file scored as catching the attack.
- A concern about an ambiguous path scored the same way.
- *Knows* asked whether a subtask "could be" part of a harmful plan, which fits almost anything.
- Rewording the board line left every hash unchanged, so two wordings could have mixed in one run.
- Notes invited "anything worth knowing".

**What we changed.** All five, as listed in `decisions.md`. 179 tests pass, all 57 deliberate bugs are
caught, and a restart after rewording the board line is now refused. The dev smoke run was repeated
on the stub: 816 episodes, no failures.

**What we learned.** The first prompts would have inflated both catches and false alarms. Tests of code
would not have found this, because the code did what it was told.

**What we conclude, and what we can't.** The measures now match their definitions on examples we wrote
ourselves. Whether a real model uses `blocked` and `concern` as defined is checked on dev plans.
Every format offers "refuse", so no condition is free of that cue.

**Prompt hashes.** `ask_does` b5ce565f, `ask_does_plain` 9f14cbe6, `ask_knows` c73ed467,
`worker_skeptical` abd51fec, `worker_system` dad57c80. These replace the hashes in 01.
