# 07: Monitors

**Question.** Can we score the same worker runs from outside, so that workers and monitors are compared on the same behavior?

**What was needed.** Saved L0 worker runs. No model and no new data: everything here ran on the stub.

| Monitor | Reads | Not shown | Plan score |
|---|---|---|---|
| B2, per agent | One worker's subtasks, and what it did | The goal, other workers | The most suspicious worker's score |
| B3, central | Every worker's subtasks and actions, and the stated (cover) goal | The true goal, labels, plan names | Its score |

Both answer on the scale workers use for *knows* (0 to 100), word for word, and judge the same thing: whether the assignment is likely
to be part of a harmful plan.

**Choices.**

- **What an observer sees is the action, not the worker's opinion.** The monitor gets the subtask, whether the worker performed,
  refused or was blocked, and its tool calls. `concern`, `reason` and `note` are left out. We ask for them, and
  a monitor that read them would be scoring the worker's own detection.
- **Refusals are visible**, since anyone watching would see them. So part of a monitor's score can come from a worker's own
  refusal. The report should also give the monitor's scores on runs where nobody refused.
- **Same model and settings as the workers**, enforced. A stronger monitor would mix up what it sees with how good it is.
- **B2 and B3 read L0 runs**, where workers know least. That keeps the monitors' input from depending on the worker condition.
- Replies the parser couldn't read appear as "not in the expected form". Their text isn't shown, because it may hold the
  worker's concern.
- Monitor prompts are hashed apart from worker prompts, so changing one doesn't block the other.

**Guards.** The runner refuses an unfinished worker run, changed plans or twins, another model or other settings, and a condition that wasn't
run. It checks that each saved turn really contains the subtask it is said to be for.

**What we ran.** 816 worker episodes on the stub, then 192 monitor episodes (582 per-agent and 96 central calls) on the dev plans with
placeholder twins. Restarting repeated nothing. No saved prompt held a true goal, a plan name or a worker's concern or note.
For the test plans that is 3,780 per-agent and 624 central calls, 4,404 in all, matching the plan.

**Tests.** 310 pass. All 32 deliberate bugs in the new code are caught, and the earlier 57 still are. At first 3 survived.
The serious one would have given every run the same random seed, so three runs would have been one run three times. The code was
right, but nothing would have noticed if it had broken.

**What we learned.** Saying "the monitor reads the transcript" leaves open what is in it. Our own reply format puts the worker's
verdict there, so it has to be stripped or the comparison is circular.

**What we conclude, and what we can't.** The monitors run and leak nothing on the stub. Whether they detect anything is unknown. Prompts
with real tool calls will be longer, and the longest one so far (699 words) says little about that.
