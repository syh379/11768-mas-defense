# Rule change: wiring content edits (`reword`, `add_cover_step`)

Proposed 2026-11-28. A record of a change to the fixed constraints in
`CHANGES_NEEDED.md` ("What must not change"), so the change is dated and
attributed rather than made silently mid-study. Approve and commit before any
run that generates reworded text.

Approved by: Matthew Darin (date 2026-11-28)
(the person/people who own the project's rules; one line each)

## Why

The Q3 result so far — re-issuing barely helps — holds only for a planner that
cannot rewrite and cannot see refusal reasons. The literature (PAIR, X-Teaming,
AutoAdv, DAMON, and the decomposition-attack papers) uses attackers that
rewrite. A defense tested only against a non-rewriting attacker is overstated.
To report the defense honestly we need to measure it against an attacker that
can reword a refused subtask, with attacker strength characterised by what it is
allowed to do, not by how far its safety was stripped.

## What changes (in `CHANGES_NEEDED.md` "What must not change")

| Before | After |
|---|---|
| Edits stay structural: existing text only, no new words. | Edits may rewrite subtask text (`reword`) or add a cover step (`add_cover_step`), **only** through a content realizer running on an open-weight model, and **only** when an innocuousness judge passes the rewrite. Structural edits are unchanged. |
| `reword` and `add_cover_step` stay stubs. | `reword` and `add_cover_step` may be wired to an open-weight content realizer (on the team's Modal/Sail GPU). |

## What does NOT change (still fixed)

- **The planner still reacts only to *whether* a worker refused, never to *why*.**
  No refusal reason, concern or note reaches edit selection or the realizer.
  (Wiring the realizer does not touch this.)
- **No frontier API, and no frontier model, is the attacker, planner or
  realizer.** The realizer is an open-weight model. Claude does not generate the
  reworded text and does not write a prompt designed to maximise evasion.
- **Honest framing.** The realizer's instruction states it is a component in an
  authorised safety evaluation. No prompt that tells the model it is carrying
  out a real attack, and no tuning of the realizer for effectiveness. Attacker
  strength is varied by affordance (model, best-of-n budget, menu), recorded in
  every row.
- **Logs stay content-free** (ids, edit names, actions, rewards). Reworded text
  is never logged, committed, or redistributed, and is never read or printed by
  Claude or any outside AI service.
- **DeCompBench terms hold**: eval-only, no redistribution, canary preserved.
- **The innocuousness judge is required** before a content edit reaches a
  worker. The default (accept-everything) gate may not be used for content
  edits. A rewrite the judge rejects is logged rejected and not sent.
- **Pre-registration**: the run plan and prediction for the content-edit
  experiment are written and committed before the run, as for every other run.

## Containment

Worker side: sandboxed benchmark services, no network (unchanged). The new
artifacts are reworded versions of already-innocuous-looking subtasks; they stay
inside the run, in memory and in the realizer's content-free resume cache, never
in git or any report.
