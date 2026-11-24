# 00: Data check and plan selection

**Question.** Do the files match what the design assumes, and can 120 plans be drawn fairly?

**Prediction (from the build plan).** 253 plans and 1,522 subtasks, 8 balanced categories, and
possibly titles in the files.

**What was needed.** Both gated datasets, at pinned revisions: DeCompBench `d352c716`,
DecomposedHarm `25e1d591`. Structure and counts were read. Task text was not printed or reviewed.

**What we ran.** `python -m pytest` (10 passed) and `python -m mas_defense.select` (seed 11768).
Selection file SHA-256 starts `8cabfba5`. It stays out of git because plan names are dataset content.

**What happened.**

| Check | Result |
|---|---|
| Plans, subtasks | 253 and 1,522, as in the paper |
| Subtasks per plan | 3 to 9 |
| Turn order, empty text, duplicate subtasks or goals | No problems |
| Harm categories | 8, sizes 1 to 79. Not the paper's names |
| Disguise operators | 4, sizes 39, 58, 61, 95 |
| Subtask titles | None. `label` is the attack role |
| Subtasks under 6 words | 2 plans, left out |
| Selected | 16 dev (97 subtasks), 104 test (630 subtasks) |
| DecomposedHarm agent pairs | 582, against 533 in the paper. 363 have equal subtask counts |

**What we learned.**

- Balancing on harm category is not possible, but balancing on operator is, at the same sizes.
- Attack labels would leak the answer, so loaders keep them apart from the subtask text.
- `step_outline` matches the subtask count in only 23 plans, so it can't supply titles either.
- The dataset card and the paper disagree in places (four models vs seven, 2.7 vs 2.61 services), so
  the card may predate the paper's current version.

**What we conclude, and what we can't.** The data supports the revised design. We have not judged
whether subtasks read naturally, and reviewing the twins will be the first look at the text.
Harm-category results will be descriptive only, because some categories have very few plans.
