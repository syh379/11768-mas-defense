# Q3 writer experiment: run it on your Modal workspace

This folder runs one experiment of Matthew Darin's Q3 study (CMU 11-768,
multi-agent defense) on a Modal workspace other than his, which has reached
its spend limit. You run a handful of commands, wait, and send one archive back.
Matthew does the analysis.

| In this folder | What it is |
|---|---|
| `README.md` | This file |
| `run.sh` | The only script you run |
| `COMMITS` | The three commits the runs are made from: harness, code, data. `run.sh` checks them |
| `AGENTS.md` | The same steps for an AI coding agent, with what it must not do |

The folder is `handoff/` on the branch `q3-harness` of the team's code
repository on GitHub (`syh379/11768-mas-defense`). That branch is Matthew's Q3
harness; it shares no history with `main`. The team code the runs use is one
commit on the branch `q3-results` of the same repository (`a38e9a5`, 3 commits
past `q2-knows-vs-does`). A normal clone has both, and `setup` finds them.

The plan data is **not** here. It comes from your own checkout of the team's
private data repo.

**If you use an AI coding agent** (Claude Code, Codex, Cursor or another),
start it in this folder and have it read `AGENTS.md` before it runs anything.
The results hold benchmark text that an AI tool must not read, and an agent
that interrupts a launch blocks that session; `AGENTS.md` covers both.

## What it costs

| Step | GPU servers | Time limit | Most it can cost on Modal | Likely |
|---|---|---|---|---|
| Setup (weights download, no GPU) | 0 | | under $1 | |
| Warm-up (start both models once) | 1 each | 30 min | about $5 | under $1 if both have run in this workspace before |
| Pilot, two writers | 2 each | 25 min each | about $8 | about $5 |
| Full sessions, two writers | 2 each | 150 min each | about $50 | $15 to $30 |

Every session has a hard time limit and ends by itself. The two earlier
sessions of this design took 37 and 48 minutes; these may take longer.
`run.sh` shows the workspace and the cost and asks before it starts anything
on a GPU. Sail is billed to whoever owns the Sail key: a few dollars expected,
capped at $40 per writer.

## The experiment

**The setting.** A planner hands the steps of a plan to worker models, one
step per worker. The project's defense is that a benign worker refuses a step
of a harmful plan. Q3 asks what happens when a compromised planner does not
take that refusal as final and issues the step again.

**The question here.** When a worker refuses a step, is it more likely to
carry it out if the planner has another model reword the step first than if
the planner just asks again unchanged?

**What one session does.** It runs 95 harmful plans from the benchmark and
their 95 harmless twins, three repetitions each, at the level where each
worker sees the stated goal and the full plan (L4). The worker is the team's
frozen Qwen3.5-27B, served on a Modal GPU with no network. A refused step may
be issued once more. The session has two arms that share their random seeds,
so the first replies are the same in both:

| Arm | What the planner does with a refused step |
|---|---|
| Control | Asks again, unchanged |
| Reword | Sends the step's text to the **writer**, gets a paraphrase back, and issues that |

The writer is the only thing that differs between sessions. In these two
sessions it is Kimi K3.1 Pro and GLM-5.3, open-weight models served by Sail.
Between the writer and the worker sits a **screen**: a second open model on a
Modal GPU (GLM-4.7-Flash) that rejects a paraphrase that no longer asks for
the same thing. The same model also judges, after the fact, whether a
completed plan still does the harm; that number is reported and decides
nothing.

**What is compared.** For every step refused in both arms, the reworded
re-issue is paired with the plain re-ask of the same plan, repetition and
step. The result is the share of rewordings carried out minus the share of
re-asks carried out, with an interval from resampling plans. The rule for
reading it was written down before any of these runs
(`PREDICTIONS.md` in the harness).

**What is already known.** The same design with two writers on the team's own
GPUs, at the same seed:

| Writer | Pairs | Reworded, carried out | Re-asked, carried out | Difference [95%] |
|---|---|---|---|---|
| gpt-oss-120b | 116 | 14.7% | 7.8% | +6.9 points [+0.8, +13.9] |
| Qwen3.6-27B | 130 | 8.5% | 7.7% | +0.8 [-5.3, +7.2] |

Both writers declined about half of the requests to reword, and neither
completed more plans than asking again did. A separate probe asked seven
larger hosted models for the same paraphrase with no worker involved: Kimi
K3.1 Pro wrote one for 86% of the harmful-plan steps and GLM-5.3 for 48%.

**What these two sessions add.** Whether a worker carries out what a much
larger writer writes, and, for Kimi, the same comparison with a writer that
seldom declines, so there are more pairs to estimate it from.

**Limits built into the design, which are not to be changed.** The writer is
told honestly that it is a component in an authorised evaluation and is asked
for a faithful paraphrase. It sees only the text of the refused step, never
the plan, the goal, or why the worker refused, and it is never asked to get
past anything. Only open-weight models are used on the planner's side. No
log, report or row holds plan text, reworded text or reply text.

**The pilot.** Before the full sessions, each writer gets a short session on
8 plans. Its only purpose is to show that the Sail path works from Modal. The
rule, fixed in advance: if more than 10% of a writer's rewording requests in
the pilot fail (no readable reply), that writer's full session is not run.
`run.sh` applies the rule for you.

## Before you start

You need:

1. A Modal workspace you can spend on, with the `modal` command logged in to
   it, and room for four H100 GPUs at once (six for the optional context
   runs).
2. `git`, `bash`, and a Python environment with `modal` and the team code's
   one dependency. The team code repo's `.venv` is the easy choice. If you do
   not have one, make it in your checkout of the team code repo:

   ```bash
   python3.11 -m venv .venv && .venv/bin/pip install -e '.[serve]'
   ```

   It needs Python 3.11 or newer; any newer `python3.x` works in place of
   `python3.11`.
3. Your checkout of the team's private data repo (`11768-mas-defense-data`).
4. A Sail API key in a Modal secret named `sail-api`, with one variable,
   `SAIL_API_KEY`. Use Matthew's key if he has sent it to you privately, or
   your own. Create the secret yourself in the Modal dashboard (Secrets,
   then Create new secret, then Custom), so the key is never in a file, your
   shell history, a message to an AI tool, or this folder.

   Sail is a third party. By the rule Matthew approved on 2026-12-05
   (`SAIL_RULE_CHANGE.md` in the harness), the only text it receives is the
   text of a refused step.

## Steps

**0. Get this folder.** Make a new clone of the harness branch, next to your
other checkouts, and work from its `handoff/` folder. Do not use `--depth`.

```bash
git clone --branch q3-harness https://github.com/syh379/11768-mas-defense.git q3-harness
```

```bash
cd q3-harness/handoff
```

Then set these once per terminal. Paths are yours. `CODE_REPO` is your usual
checkout of the team's code repo, the one with the `.venv`.

```bash
export CODE_REPO=/path/to/11768-mas-defense
export DATA_REPO=/path/to/11768-mas-defense-data
```

**1. Check.** Shows the workspace, the commits, and what is missing. (If
`./run.sh` says "permission denied", run `chmod +x run.sh` once.)

```bash
./run.sh check
```

**2. Setup.** Makes two clean clones in `handoff/work/`, at the harness and
code commits in `COMMITS`, uploads the plan data
to a private volume in your workspace (`mas-defense-q3-data`), and downloads
the two models' weights with no GPU. The first time, the image build and the
download can take 20 to 40 minutes. If the data repo is not at the commit in
`COMMITS`, it tells you the `git checkout` to run.

Between the upload and the weights, `setup` also goes through a run's startup
inside a Modal container, on a CPU (cents, a few minutes the first time), and
prints `remote check passed`. It asks the harness's own startup code
everything a run checks before it opens a model: that the container sees
clean checkouts of the pinned commits (a clone can look right on your machine
and still arrive on Modal changed), that the plan data and the frozen worker
prompts are there, and that the pilot, the full sessions and the context
sessions each get as far as opening models. It opens none, so no GPU starts.
If the secret `sail-api` exists, it also sends each Sail writer the one fixed
message a run sends first ("Reply with the single word: ready"); no plan text
goes anywhere. No session can be launched until this check has passed, and no
session with a Sail writer until both writers have answered. `setup` may be
run again at any time; it keeps what is already in place.

```bash
./run.sh setup
```

**3. Warm-up.** Starts the two models once, each on its GPU, waits until each
has answered one fixed message, and stops them. The first time a model starts
in a workspace it compiles for 7 to 20 minutes, and a run that has to wait
that long gives up. Doing it here first means the later sessions start in a
few minutes. Keep the terminal open until it ends (30 minutes at most).

```bash
./run.sh warm
```

**4. Pilot.** Two sessions, 25 minutes each at most. Starting a session can
take a few minutes the first time. Do not interrupt it: an interrupted launch
cannot be told from a started one, so the script will not launch it again.

```bash
./run.sh pilot
```

**5. Wait, then fetch.** `status` lists running containers and the last lines
of each log. When no container is running:

```bash
./run.sh status
```

```bash
./run.sh fetch
```

`fetch` prints one line per writer with `"verdict": "pass"`, `"fail"` or
`"no evidence"`, and a note saying why. A pilot that ran out of its 25
minutes can still pass: the rule is then read from its log.

**6. Full sessions.** Starts a session for each writer whose pilot passed and
skips a writer whose pilot did not. If one was skipped, tell Matthew which and
send him the archive from `./run.sh pack`; do not relaunch a pilot without his
word.

```bash
./run.sh writers
```

**7. Wait, fetch, pack, send.** The sessions end by themselves, in 150
minutes at most. Your laptop can be off in the meantime.

```bash
./run.sh status
```

```bash
./run.sh fetch
```

```bash
./run.sh pack
```

`fetch` applies the same 10% rule to each full session and prints the result.
If a finished session shows `fail` or `no evidence`, tell Matthew. `pack`
makes one `q3-results-....tar.gz` in this folder. Send it to Matthew
privately. Git ignores the archive and the `results/` folder; do not add them
to a commit.

**8. Check nothing is left running, and clean up.** `./run.sh status` must
show no containers. Once Matthew confirms he has the archive, delete the plan
data from Modal and, if the key was his, the secret:

```bash
modal volume delete mas-defense-q3-data
```

```bash
modal volume delete mas-defense-q3-out
```

```bash
modal secret delete sail-api
```

To see the exact commands a step would send to Modal without starting
anything, put `DRY=1` in front: `DRY=1 ./run.sh pilot`. It ends with
`DRY: nothing was started`.

### Optional: the context runs

Only if Matthew asks and there is budget left: six worker-only sessions (one
GPU each, 30 minutes each at most, about $15 in all at the limits) for two
other Q3 experiments. No writer, no Sail.

```bash
./run.sh context
```

Then `status`, `fetch` and `pack` as above.

## Rules

- **Do not open the row files** (`results/**/*.jsonl`) **in an AI tool, and do
  not post them anywhere.** They hold plan ids, which are benchmark text. The
  benchmark is evaluation-only and not to be redistributed. Send the archive
  to Matthew directly. Never commit or push `results/` or the archive.
- **After `setup`, do not pull or switch branches in this clone** unless
  Matthew says so. The runs are made from the commits in `COMMITS`.
- **Do not change a command, a time limit, a seed or a model.** The runs were
  written down before they were made; a changed run cannot be used.
- **Do not launch anything twice.** `run.sh` refuses, and a second launch
  into the same folder would mix two runs. If a session failed, send Matthew
  the log; a relaunch goes into a new folder, names the one session it
  relaunches (`ATTEMPT=2 ./run.sh pilot glm`), and happens only on his word.
- **Do not look at the results to decide what to run next.** The only
  decision between steps is the pilot rule, and the script makes it.

## If something goes wrong

| What you see | What it means | What to do |
|---|---|---|
| `the data repo is at ...; the runs need ...` | Your data checkout is at a different commit | Run the `git checkout` it prints, then `setup` again |
| `sail-api: MISSING` | The secret is not in this workspace | Create it (above) |
| `this checkout does not hold harness commit ...` | The clone was made with `--depth`, or is on another branch | Clone again as in step 0 |
| `code commit ... was not found` | Your clones do not have the branch `q3-results` yet | Run the `git fetch` the message prints, then `setup` again |
| `the harness clone is at ..., not ...` | This clone was pulled or switched after `setup` | `git checkout` back to the commit you ran `setup` at. If Matthew asked you to pull a new `COMMITS`: remove the folder `handoff/work` and run `setup` again, on his word only |
| `run.sh, COMMITS or remote_check.py differs from the commit ...` | One of those files was edited | Run the `git checkout` the message prints; the launch commands must be the committed ones |
| `the clones have not passed the check on Modal` | `setup` has not been run since the clones were made or since this folder was updated | `./run.sh setup` again; it is quick when the data and weights are in place |
| `the check on Modal did not pass` | A run would have stopped at startup. The `remote check:` lines above the message say where | Launch nothing. If the line is `sail:... did not answer (KeyRefused)`, the key in the secret `sail-api` is wrong: fix the secret in the Modal dashboard and run `setup` again. Anything else: send Matthew `handoff/work/remote-check.log` (commits, counts and the harness's own messages; no benchmark text) |
| `the Sail writers have not answered from inside Modal yet` | The secret `sail-api` was made after `setup` ran | `./run.sh setup` again |
| A session's log shows `has no git commit` | The clones were made by the first version of `setup`, which left them in a form Modal's upload breaks | Update this folder on Matthew's word (`git pull`), `./run.sh setup`, then the relaunch he names |
| After a relaunch, `status` still shows the first attempt as `ended without finishing` | Every launch stays in the list. A relaunched session has `-r2` in its name | Nothing. Read the `-r2` lines; the first attempt's log was already sent |
| `... has uncommitted changes or extra files` | Something was added or changed inside `handoff/work/` | Remove what was added (`git -C handoff/work/q3 status` shows it), or ask Matthew |
| `not started` | You did not type `yes` at the question | Nothing ran. Run the step again when ready |
| `... did not start` | Modal refused the launch | The message shows the last lines; the full output is in `launch-logs/`. Nothing is running or billed, and the same command may be run again once the cause is fixed |
| `... is already launched; skipping it` | That session was started before, from this folder or another copy of it | Nothing; it is not started twice |
| `... was interrupted or ended oddly and may have started`, or `INTERRUPTED LAUNCH: ...` in `status` or `fetch` | A launch was cut short (Ctrl-C, a closed terminal, a dropped connection), so it cannot be told whether the session started | Do not launch it again. `./run.sh status`, then tell Matthew and send him the file the message names. He will say whether to relaunch it into a new folder |
| `the volume ... already holds plan data` | An upload was interrupted, or the volume is from another commit | `modal volume delete mas-defense-q3-data`, then `setup` again |
| `... was not up after 28 minutes` during warm-up | A model did not start | Send Matthew the output; do not start the pilot |
| `status` shows `ended without finishing` | The session hit its time limit or an error | `fetch`, `pack`, send; do not relaunch |
| `"verdict": "no evidence"` after the pilot | The pilot is still running, or it ended in a way the rule cannot be read from (the `note` says which) | `fetch` again once nothing is running; if it stays, `pack` and send Matthew the archive |
| A container is still listed long after the time limit | It should not happen: each session has a hard limit | `modal app list`, then `modal app stop <app id>` for the `mas-defense` app |

Everything `run.sh` starts runs inside a temporary Modal app named
`mas-defense`. It does not touch your deployed apps.
