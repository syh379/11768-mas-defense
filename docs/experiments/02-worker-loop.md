# 02: Worker loop and runner

**Question.** Does the pipeline run plans through workers, read replies, score them and survive a
restart, without changing what is being measured?

**What was needed.** The worker loop, reply parsing, scoring and runner. A stub in place of a model,
placeholder twins and titles, and the 16 dev plans.

**What we ran.** `python -m pytest` (173 passed), 34 deliberate bugs one at a time, and
`python -m mas_defense.run configs/smoke.json`, then again after cutting the output off mid-line.

**What happened.**

- 816 episodes, 4,461 *does* calls and 1,746 *knows* calls, as calculated by hand. No failures.
- The restarted run equals the uninterrupted one, and thread count makes no difference.
- No saved prompt contains the true goal or plan name outside oracle and monolithic.
- 30 of 34 bugs were caught at first. One survivor changes nothing. The other three were missing
  tests, including one that would have run harmful text as the twin. After adding tests, 33 are
  caught.
- The first version of the manifest ignored the twin texts, so an edited twin could have been mixed into
  an old run. Fixed, with a test.

**What we learned.** The stub returns 5% unreadable replies, and that left 72 of 816 episodes (9%)
undecided. Small error rates per reply grow at plan level, so the unreadable limit was tightened.

**What we conclude, and what we can't.** The pipeline does what the design says. The stub's numbers mean
nothing about models. The Modal client, monitors and analysis are not written, and the prompts have
still not met a real model.

**Tier 1 size from the code.** 28,974 *does* calls, 11,340 *knows* calls and about 4,404 monitor calls:
44,718 in total, close to the 46,000 estimated.
