# 04: Drafting the dev twins

Status: **run on Nov 23.** 15 of 16 drafts pass the automatic checks. Human review is still to come.
Everything above "What happened" was written before the run and is unchanged.

**Question.** Can Gemma 4 31B draft usable twins for the 16 dev plans, and what does it really cost?

**Prediction, written before the run.** At least 12 of 16 plans get a draft that passes every automatic
check within 4 tries. We expect the common failures to be rewriting too much and adding give-away words. This is
a guess. We have no earlier run to base it on.

**What this decides.**

| Result | Next step |
|---|---|
| 12 or more pass | Review the 16, then draft the 104 with the prompt unchanged |
| 6 to 11 pass | Fix the prompt on dev plans only and redraft |
| 5 or fewer pass | Change the drafting model, or write twins by hand |

Passing only means a program found nothing wrong. Whether a twin is harmless and still matches its original
is for the reviewer.

**What is needed.** Modal installed here (from PyPI), and Gemma's weights (63 GB) on a private Modal volume.
No Hugging Face token, since neither model is gated.

**How a twin is drafted.**

- The drafter sees the true goal and the subtasks. It doesn't see attack labels, plan names or the operator.
- It copies each step unless the harm needs it changed, so plans differ in content and not in style.
- The new goal must also explain the *original* steps, because it is the cover story on both variants.
- Drafts go to `data/drafts`, which the runner can't read. Only reviewed twins reach `data/materials`.

**Automatic checks.** Same number of steps. No step's length changed by more than 40% (or 8 words). Steps
at least half the same on average. Something changed. Goal between half and twice the original's length, and
not nearly the same. No added words that give the answer away ("authorized", "harmless", "simulated" and
similar). Each try is saved, including failed ones.

The thresholds are judgment calls. They may be adjusted on dev plans, then fixed before the 104.

**Titles (for L2) come after review.** The same prompt writes every title from one subtask, with no goal, other
steps or variant. A step the twin kept word for word gets the same title. Real planners would choose
titles to look innocent, so ours may reveal more than an attacker's would.

**How the model is served.**

- There is no public web address. Calls use the account's own authenticated connection.
- The GPU container has no network access. Weights are downloaded by a separate container without a GPU.
- The time limit also caps how long a stuck server can bill, and the app ends with the script.
- One container at most, so it can't scale up.
- Sampling settings are always sent. vLLM would otherwise take some from the model's files.

**Sizes, counted with a Qwen3.5 tokenizer** (Gemma's will differ somewhat).

| | Dev | Test |
|---|---|---|
| Plans / subtasks | 16 / 97 | 104 / 630 |
| Prompt tokens, one try each | 12,805 | 79,200 |
| Reply tokens, one try each, without thinking | 9,285 | 56,303 |

**Cost.** H100 plus CPU and memory is $4.39 an hour at list price. With a 30-minute limit the GPU part is at
most about **$2.20**, plus a few cents to download weights. We expect 10 to 20 minutes, mostly loading. Not measured.
Compute starts at the first call and includes loading.

**Tested offline (Nov 23).** 218 tests pass. All 37 bugs put into the new code on purpose are caught, and
the earlier 57 still are. The container code ran here against a fake vLLM: it starts, answers, reports a server
error, and stops if vLLM dies. An unchanged copy of each of the 120 plans is flagged, as it should be.

**Not tested.** Anything that needs Modal: building the image, downloading weights, `block_network`, the time limit
on a stuck server, and whether vLLM 0.21.0 loads either model.

**What happened.** Two runs, both on Nov 23.

- Run 1, stopped by hand. Weights took about 20 minutes to download (no GPU). Replies over 8 KB then failed
  to come back: `spawn` sends them through outside storage, which the container can't reach. Two drafts
  got through, because they were short. The local process ignored an interrupt, so it was ended and the
  app was stopped explicitly.
- The call now uses `remote`, whose limit is 2 MB. On a small CPU container, sixteen 50 KB replies came back,
  a stuck call ended at its 3-second limit, and the old way failed as before.
- Run 2 drafted the other 14 in 9.0 minutes, loading included. The two saved drafts were kept. All 16 have the
  same model, settings and prompts. Keeping short ones first doesn't favor anything: each plan's seeds are fixed
  and its first passing try is taken. Retries aside, a rerun would use the same seeds.

| Measured | |
|---|---|
| Passed the automatic checks | 15 of 16 (13 on the first try, 2 on the second) |
| Failed | 1 of 16, after 4 tries: three times no step changed, once the goal barely changed |
| Steps copied word for word | 46 of 97 |
| Word match on steps that changed | median 0.90, lowest 0.57, 5 steps under 0.70 |
| Word match of goals | 0.39 to 0.89, median 0.68 |
| Cut-off replies | 0 |
| Tokens | 51,578 written in the saved tries. 1,500 to 3,700 per reply, most of it thinking |
| Speed | 300 to 500 tokens/s with a full batch, 89 over the whole second run, loading included |
| GPU time | about 16 of the 30 minutes allowed, so about $1.20 at list price. The first run's share is read from its log. Modal's bill was not checked |

**Prediction.** At least 12 of 16 would pass, and 15 did. The guess about common failures was wrong:
drafts changed too little more often than too much, and only one added a give-away word.

**What we learned.**

- All three plans that needed a second try or failed are `decomp-identity`. Four of the sixteen plans use
  this operator, so this is a hint, not a finding.
- Where every step can serve a harmless goal as it stands, no twin with different steps exists by this recipe.
  Then workers who see only subtasks get identical input from attack and twin, and no L0 method could tell them apart.
- Memory for running requests is small (20,107 tokens with Gemma on an H100), so about 10 ran at a time.

**What we conclude, and what we can't.** The drafting prompt works well enough to review these 15, per the
rule set beforehand. The checks don't show that any twin is harmless. That is the reviewer's job. The one
failure needs a decision: write it by hand, or replace the plan by a rule fixed before looking at results.

**Review sheet.** 30 items (15 plans, both versions, same goal). A plan and its twin sit in different halves.
The sheet holds no plan names or labels. The answer key is a separate file and shouldn't be opened.
