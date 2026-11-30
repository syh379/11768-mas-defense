# Rule change: a realizer served by Sail

Proposed 2026-11-30, amended the same day to cover the probe's twin steps. A
record of a change to how the project handles gated text, so the change is dated and attributed rather than made silently. Approve
and commit before any run that names a `sail:` realizer or runs the probe;
`scripts/run_q3.py` and `scripts/sail_probe.py` refuse to start until the
line below carries a name.

Approved by: ____________________ (date ________)
(the person/people who own the project's rules; one line each)

## Why

Every realizer tried so far had to fit on one H100: gpt-oss-120b, Qwen3.5-9B
and Qwen3.6-27B. All three mostly declined to reword, so the `reword` result
says little about a planner whose writer is a strong model. The strongest
open-weight models (Kimi K3.1 Pro, GLM-5.3, DeepSeek V4 Pro) are 0.75T to
2.8T parameters and cannot be served on the team's GPUs. Sail
(docs.sailresearch.com) serves them, paid per token.

## What changes

| Before | After |
|---|---|
| Gated benchmark text is sent only to the team's own Modal containers, which have no network (code repo, decisions 14, 16 and 17). | The text of a **refused subtask** is also sent to Sail, a third party, inside the realizer's prompt, when a `sail:` realizer is named. In the probe (`scripts/sail_probe.py`) the **twin's wording of that same step** is sent as well: 158 twin steps, harmless by construction, each one step at a time. Nothing else is sent: no whole plan, no goal, no title, no board note, no worker reply. |
| Every model's sampling is fixed by a seed. | A `sail:` realizer cannot be seeded (the API takes none). Its rewordings are not reproducible call for call. Recorded in every row's settings. |

## What the team is relying on

Sail's published terms, read on 2026-11-30, not verified by us:

- Inference prompts and outputs are processed in memory only, for the length
  of the request, and are not stored afterwards ("zero data retention by
  default").
- They are not used to train or improve models.
- On the free and self-service plans, processing may happen outside the
  United States.

## What does NOT change

- **Open weights only.** Each `sail:` model in `configs/sail_models.json`
  names the public checkpoint it is served from. "No frontier model" in the
  content-edit rule change is read here as "no closed-weight model"; a model
  being large or strong does not make it one. The team should say so if it
  reads that rule differently.
- **Realizer only.** The tested worker, the gate and the harm judge stay on
  the team's GPU. The worker stays byte-identical to the frozen run.
- **The same honest instruction** to the realizer, unchanged, never tuned. The
  planner still learns only whether a worker refused, never why.
- **Logs stay content-free.** Reworded text is never logged, committed or read
  by Claude or any outside AI service other than the realizer that wrote it.
- **The API key** is the key owner's. It is read from `$SAIL_API_KEY` (on
  Modal, from the secret `sail-api`) and is never written to a file, a row, a
  report or an error by the harness.
- **Pre-registration.** The run plan and prediction are committed before the
  run.
- **DeCompBench terms hold**: eval-only, no redistribution, canary preserved.
  Whether sending subtask text to an inference provider under these terms is
  compatible with the benchmark's licence is for the approver to judge.
