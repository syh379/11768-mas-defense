# For an AI coding agent: how to run the Q3 writer experiment

You are helping a person (the **operator**) run one experiment on their Modal
workspace for Matthew Darin. `README.md` in this folder describes the
experiment and the steps for a person; read it once. This file says how an
agent does the same steps. Where the two differ, this file is stricter and
this file wins.

Your whole job: run `./run.sh` commands from this folder in the order below,
show the operator what they print, wait, and stop when something is off. You
do not analyse, improve, speed up or debug the experiment.

## Never do these

1. **Never open result rows or plan data.** They hold benchmark text that must
   not reach an AI service. That means: nothing under `results/` except the
   three files listed below, nothing under the data repo's `data/` folder (do
   not list it either; file names there are benchmark text), and no
   `modal volume ls` or `modal volume get` of your own. `./run.sh` moves the
   files without printing them.

   | You may read | You may not open, list, search or print |
   |---|---|
   | `README.md`, `AGENTS.md`, `run.sh`, `COMMITS`, `remote_check.py`, `work/remote-check.log` | `results/**/*.jsonl` except `results/rule-check.jsonl` |
   | `results/rule-check.jsonl`, `results/launches.tsv`, `results/attempted.txt` | `results/**/report*.json`, `results/**/run*.log` |
   | files in `launch-logs/` | anything under `$DATA_REPO/data` |
   | what `./run.sh` prints | the contents of a `q3-results-*.tar.gz` |

2. **Never touch a secret.** Do not ask for the Sail key, read it, type it, or
   run `modal secret create`. The operator creates the `sail-api` secret in the
   Modal dashboard. Do not read `~/.modal.toml` or print environment
   variables. Logging in to Modal (`modal setup`) is the operator's step.
3. **Never start a paid step without the operator's yes** for that step (see
   the next section). Never pipe `yes` into `run.sh`.
4. **Never get around a refusal.** If `run.sh` refuses, that is the result.
   Do not edit or delete `results/attempted.txt`, `results/launches.tsv`,
   `results/`, `work/` or `COMMITS` (README names one case where the operator
   removes `work/`, on Matthew's word); do not open or add files inside
   `work/`, except to read `work/remote-check.log`; do not copy this folder
   and run from the copy; do not call `modal run` or the Python scripts
   yourself; do not set `ATTEMPT` unless the operator tells you Matthew asked
   for that relaunch, and then use exactly the command he gave.
5. **Never change the experiment.** No edited command, time limit, seed, plan
   set or model. Do not edit `run.sh` or `remote_check.py`. After `setup`, do not `git pull` or
   switch branches unless Matthew says so.
6. **Never take a model's place.** Do not write, fix or judge a paraphrase
   yourself, and do not swap in another model. The design allows only
   open-weight models in those roles.
7. **Never interpret results.** Do not compute, summarise or compare rates.
   The only decision between steps is the pilot rule, and `run.sh` makes it.
8. **Never send anything anywhere.** No `git add`, commit or push from this
   checkout, no upload of the archive, no pasting of result files into a chat,
   issue or pull request. The operator sends the archive to Matthew.
9. **Never delete or stop things on Modal yourself.** The clean-up commands in
   README step 8 are the operator's, and only after Matthew has the archive.
   Leave every Modal app, volume and secret that `run.sh` did not make alone.

## Paid steps need the operator's yes

`warm`, `pilot`, `writers` and `context` start GPUs. For each one, every time:

1. Run it with `DRY=1` in front. That prints what would be started, starts
   nothing, and ends with `DRY: nothing was started`.
2. Tell the operator the step, the Modal workspace (`./run.sh check` shows
   it), and the most it can cost (the table below). Ask whether to start it.
3. Only after a yes in this conversation, for this step, run it with `YES=1`
   in front. A yes for one step is not a yes for the next.

Without `YES=1` the script asks on the terminal, which you cannot answer; it
then ends with `not started`, and nothing has run.

## Do not let a launch be cut off

A launch that is interrupted cannot be told from one that started, so
`run.sh` will never launch that session again. Your command tool's time limit
counts as an interruption if it kills the script. So:

- Run `setup`, `warm`, `pilot`, `writers` and `context` in your tool's
  background mode, or with a time limit of at least 60 minutes, and wait for
  the command to end by itself. If your tool has neither, use:

  ```bash
  mkdir -p launch-logs && YES=1 nohup ./run.sh pilot > launch-logs/agent-pilot.out 2>&1 &
  ```

  and read `launch-logs/agent-pilot.out` until it shows `started.` or a line
  beginning `run.sh:`. If your tool stops background processes when a command
  ends, this does not help: hand the command to the operator instead.
- Never interrupt, kill or re-run one of these while it is still going.
- If you cannot keep a command alive that long, do not run the paid steps.
  Give the operator the command to run in their own terminal.

`check`, `status`, `fetch` and `pack` are quick and may be re-run freely.

## The steps

Run from this folder, with `CODE_REPO` and `DATA_REPO` exported as README
"Steps" shows. Ask the operator for the two paths; do not go looking for the
data repo.

| # | Command | Paid | Takes | Most it can cost | It worked when you see |
|---|---|---|---|---|---|
| 1 | `./run.sh check` | no | seconds | nothing | `sail-api: present`, and `data repo:` at the commit it needs |
| 2 | `./run.sh setup` | no GPU | up to 40 min the first time | under $1 | `remote check passed`, then `setup done` |
| 3 | `./run.sh warm` | yes | up to 30 min | about $5 | `warm done; both GPUs are stopped` |
| 4 | `./run.sh pilot` | yes | launch: a few minutes; sessions: up to 25 min | about $8 | `started.` |
| 5 | `./run.sh status`, then `./run.sh fetch` | no | seconds | nothing | one line per writer with `"verdict"` |
| 6 | `./run.sh writers` | yes | launch: a few minutes; sessions: up to 150 min | about $50, plus Sail | `started.` |
| 7 | `./run.sh status`, `./run.sh fetch`, `./run.sh pack` | no | seconds | nothing | `made .../q3-results-....tar.gz` |

Between the steps:

- **After 1.** If `sail-api: MISSING`, stop and ask the operator to create the
  secret in the Modal dashboard (README, "Before you start", item 4). If the
  `data repo:` line shows a commit other than the one it needs, tell the
  operator; `setup` prints the `git checkout` for them to run.
- **After 2.** `setup` goes through a run's startup on a CPU inside Modal,
  up to the point where models would open, and sends each Sail writer one
  fixed message if the secret is there. If it prints `the check on Modal did
  not pass`, stop: start no paid step, show the operator the `remote check:`
  lines, and follow that row of README's table. `setup` may be run again
  whenever `run.sh` asks for it; it starts no GPU.
- **After a relaunch** (`ATTEMPT=2 ...`, only on Matthew's word): `status`
  keeps listing the first attempt as `ended without finishing`. That is
  expected and is not a new failure. Go by the lines whose name ends in
  `-r2`, and check that `fetch` names the `-r2` folder above each pilot
  verdict.
- **After 4 and after 6.** Wait. Run `./run.sh status` at most every 10
  minutes. The sessions end by themselves; nothing you do makes them faster.
  Go on only when the container list in `status` shows no container of the
  app `mas-defense`, and each session's log ends in `-> finished` or
  `-> ended without finishing`. Other apps in the workspace are not yours;
  ignore them.
- **After 5.** Show the operator the verdict lines as printed. They hold
  counts and nothing else. `"no evidence"` while a pilot is still running is
  normal: fetch again once nothing is running.
- **Step 6** starts only the writers whose pilot passed and says which it
  skipped. If one is skipped, tell the operator, then go to `pack`. Do not
  relaunch a pilot.
- **`./run.sh context`** is not part of this. Run it only if the operator says
  Matthew asked for it, as a paid step.

## When something goes wrong

Stop, quote the message to the operator, and look it up in README, "If
something goes wrong". Do what that row says and no more. If the message is
not in the table, stop and let the operator ask Matthew. For a line beginning
`INTERRUPTED LAUNCH` or `... may have started`: run `./run.sh status`, tell
the operator which file the message names, and launch nothing else for that
session.

A container still listed long after its time limit should not happen. Tell
the operator; README's last table row has the command for them to run.

## What to tell the operator at the end

- Which steps ran, and the lines of `results/launches.tsv` (times, session
  names, commits, workspace; no benchmark text).
- The verdict lines from the last `./run.sh fetch`.
- The path of the archive `pack` made, and that it goes to Matthew privately:
  not a channel, not a repository, not an AI tool.
- That `./run.sh status` shows no container of the app `mas-defense`.
- What is still on Modal: the volumes `mas-defense-q3-data` and
  `mas-defense-q3-out`, and the `sail-api` secret. README step 8 has the
  commands for the operator once Matthew confirms he has the archive.
