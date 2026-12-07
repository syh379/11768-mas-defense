#!/usr/bin/env bash
# Runs the Q3 writer experiment (Kimi K3.1 Pro and GLM-5.3 as writers) on your
# Modal workspace. Read README.md first. Nothing here prints plan text.
#
#   ./run.sh check             what is in place and what is missing
#   ./run.sh setup             clones, plan data onto a private volume, a check on Modal, model weights
#   ./run.sh warm              start both models once, so later sessions start fast
#   ./run.sh pilot             two short sessions (25 minutes each at most)
#   ./run.sh status            what is running, and the last lines of each log
#   ./run.sh fetch             download rows, reports and logs; apply the pilot rule
#   ./run.sh writers           the two full sessions (150 minutes each at most)
#   ./run.sh pack              one archive of everything to send back
#   ./run.sh context           optional, only if Matthew asks: six worker-only sessions
#
# Settings, as environment variables:
#   CODE_REPO   your checkout of the team's code repo (its .venv; the code commit, if this checkout lacks it)
#   DATA_REPO   your checkout of the team's private data repo (needed by setup)
#   MODAL       the modal command (default: CODE_REPO's .venv, else `modal` on PATH)
#   PYTHON      a python that can `import modal` (default: the one next to MODAL)
#   MODAL_PROFILE  the Modal profile to use, if not your active one
#   ATTEMPT=2   relaunch one named session into a new folder; only when Matthew says so
#   YES=1       do not ask before starting GPU sessions
#   DRY=1       print the launch commands and start nothing
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[ -f "$HERE/COMMITS" ] || { echo "run.sh: COMMITS is missing next to run.sh; check out the branch README.md names" >&2; exit 1; }
. "$HERE/COMMITS"

WORK="$HERE/work"
RESULTS="$HERE/results"
LOGS="$HERE/launch-logs"
DATA_VOLUME=mas-defense-q3-data
OUT_VOLUME=mas-defense-q3-out
SUF=""
case "${ATTEMPT:-1}" in
  1) ;;
  2|3|4) SUF="-r${ATTEMPT}" ;;
  *) echo "run.sh: ATTEMPT must be 2, 3 or 4" >&2; exit 1 ;;
esac

die() { echo "run.sh: $*" >&2; exit 1; }

sail_model() {
  case "$1" in
    kimi) echo kimi-k3.1-pro ;;
    glm) echo glm-5.3 ;;
    *) die "unknown writer '$1' (kimi or glm)" ;;
  esac
}

tools() {
  if [ -z "${MODAL:-}" ]; then
    if [ -n "${CODE_REPO:-}" ] && [ -x "$CODE_REPO/.venv/bin/modal" ]; then
      MODAL="$CODE_REPO/.venv/bin/modal"
    else
      MODAL="$(command -v modal || true)"
    fi
  fi
  [ -n "$MODAL" ] && [ -x "$MODAL" ] || die "no modal command found; set MODAL or CODE_REPO"
  if [ -z "${PYTHON:-}" ]; then
    PYTHON="$(dirname "$MODAL")/python"
    [ -x "$PYTHON" ] || PYTHON="$(command -v python3 || true)"
  fi
  [ -n "$PYTHON" ] && "$PYTHON" -c "import modal" 2>/dev/null \
    || die "PYTHON ($PYTHON) cannot import modal; set PYTHON to the python of the environment modal is installed in"
  command -v git >/dev/null || die "git is not installed"
}

workspace() { "$MODAL" profile current 2>/dev/null || echo unknown; }

# A launch is recorded here before Modal is asked, so an interrupted launch is not repeated.
attempted() { [ -f "$RESULTS/attempted.txt" ] && grep -qxF "$1" "$RESULTS/attempted.txt"; }

recorded() { [ -f "$RESULTS/launches.tsv" ] && cut -f2 "$RESULTS/launches.tsv" | grep -qxF "$1"; }

launched() {  # launched <label with suffix> <path of its log on the out volume>
  attempted "$1" || on_volume "$OUT_VOLUME" "$2"
}

skip_note() {  # why a launched label is not launched again
  if attempted "$1" && ! recorded "$1"; then
    echo "$1: an earlier launch was interrupted and may or may not have started. NOT launching it again; tell Matthew."
  else
    echo "$1 is already launched; skipping it"
  fi
}

named() {  # a relaunch names what it relaunches
  [ -z "$SUF" ] || [ "$1" -gt 0 ] || die "with ATTEMPT, name what to relaunch, for example: ATTEMPT=2 ./run.sh pilot glm"
}

on_volume() { "$MODAL" volume ls "$1" "$2" >/dev/null 2>&1; }

at_commit() {  # at_commit <dir> <commit> <what>
  local head
  head="$(git -C "$1" rev-parse HEAD 2>/dev/null)" || die "$3: $1 is not a git checkout"
  [ "$head" = "$2" ] || die "$3 is at ${head:0:7}, not ${2:0:7}"
  [ -z "$(git -c core.excludesFile=/dev/null -C "$1" status --porcelain)" ] || die "$3 has uncommitted changes or extra files"
}

clone_at() {  # clone_at <dir> <commit> <source repo> <ref>...: a new clone with that commit checked out
  local dir="$1" commit="$2" source ref found=1
  source="$(cd "$3" 2>/dev/null && pwd)" || return 1
  shift 3
  rm -rf "$dir.partial"
  git -c init.defaultBranch=main init -q "$dir.partial" || return 1
  for ref in "$@"; do
    git -C "$dir.partial" fetch -q "$source" "$ref" 2>>"$WORK/clone-errors.log" || continue
    if git -C "$dir.partial" cat-file -e "$commit^{commit}" 2>/dev/null; then found=0; break; fi
  done
  if [ "$found" = 0 ] && git -C "$dir.partial" checkout -q --detach "$commit" 2>/dev/null; then
    mv "$dir.partial" "$dir"
    return 0
  fi
  rm -rf "$dir.partial"
  return 1
}

# Modal uploads files, not empty folders. A clone made by clone_at has no file under
# .git/refs, so it would arrive without that folder, git would not see a repository there,
# and the run would refuse to start. A branch at the pinned commit keeps a file in it.
keep_ref() {  # keep_ref <dir> <commit>
  git -C "$1" update-ref refs/heads/pinned "$2" || die "could not write a branch in $1"
}

has_ref() { [ -n "$(find "$1/.git/refs" -type f 2>/dev/null | head -n 1)" ]; }

# A run's startup, gone through inside a Modal container with the harness's own functions,
# up to the point where models would open: both clones as the container sees them, the plan
# data, the worker prompts, and one fixed message to each Sail writer when the secret is
# there. On a CPU, for cents. No launch goes out before this has passed for the pinned commits.
remote_check() {
  local log="$WORK/remote-check.log" sail=""
  rm -f "$WORK/remote-check-ok" "$WORK/remote-check-sail"
  "$MODAL" secret list 2>/dev/null | grep -q 'sail-api' && sail=1
  echo "remote check: going through a run's startup inside Modal, on a CPU (a few minutes the first time) ..."
  if Q3_CLONE="$WORK/q3" CODE_CLONE="$WORK/code" Q3_SAIL="$sail" "$MODAL" run "$HERE/remote_check.py" \
       --q3 "$Q3_COMMIT" --code "$CODE_COMMIT" >"$log" 2>&1 </dev/null \
     && grep -q '^remote check passed' "$log"; then
    grep '^remote check' "$log"
    echo "$Q3_COMMIT $CODE_COMMIT" >"$WORK/remote-check-ok"
    if grep -q '^remote check: both Sail writers answered' "$log"; then : >"$WORK/remote-check-sail"; fi
  else
    { grep '^remote check' "$log" || tail -n 12 "$log"; } >&2
    die "the check on Modal did not pass (the lines above say where). Launch nothing; see README, If something goes wrong. The full output is in $log"
  fi
}

clones_ready() {
  [ -d "$WORK/q3/.git" ] && [ -d "$WORK/code/.git" ] || die "run ./run.sh setup first"
  at_commit "$WORK/q3" "$Q3_COMMIT" "the harness clone"
  at_commit "$WORK/code" "$CODE_COMMIT" "the code clone"
  has_ref "$WORK/q3" && has_ref "$WORK/code" \
    && [ -f "$WORK/remote-check-ok" ] && [ "$(cat "$WORK/remote-check-ok")" = "$Q3_COMMIT $CODE_COMMIT" ] \
    || die "the clones have not passed the check on Modal. Run ./run.sh setup again (quick when the data and weights are in place)."
}

unchanged() {  # the launch commands are in this script: a changed copy is not launched
  git -C "$HERE" rev-parse --git-dir >/dev/null 2>&1 || return 0
  [ -z "$(git -C "$HERE" status --porcelain -- run.sh COMMITS remote_check.py)" ] \
    || die "run.sh, COMMITS or remote_check.py differs from the commit this checkout is at. Undo the change (git -C \"$HERE\" checkout -- run.sh COMMITS remote_check.py) before launching."
}

confirm() {  # confirm <what> <most it can cost>
  [ "${YES:-}" = 1 ] || [ "${DRY:-}" = 1 ] && return 0
  echo
  echo "About to start: $1"
  echo "Modal workspace: $(workspace)"
  echo "Most it can cost: $2"
  printf "Type yes to start: "
  local answer=""
  read -r answer || true
  [ "$answer" = yes ] || die "not started"
}

launch() {  # launch <label> <folder on the out volume> <log name> <minutes> <sail: 0 or 1> <run_q3 args>
  local label="$1" folder="$2" logname="$3" minutes="$4" sail="$5" args="$6"
  local log="/out/$folder/$logname" file="$LOGS/$label$SUF.log" started prefix=""
  launched "$label$SUF" "/$folder/$logname" \
    && die "$label$SUF was already launched. Do not launch it twice; ask Matthew."
  unchanged
  [ "$sail" = 1 ] && prefix="Q3_SAIL=1 "
  if [ "${DRY:-}" = 1 ]; then
    echo "DRY: (cd $WORK/q3 && Q3_CLONE=$WORK/q3 CODE_CLONE=$WORK/code $prefix$MODAL run --detach scripts/modal_remote.py --script run_q3.py --args \"$args\" --log $log --minutes $minutes --attempts 1)"
    return 0
  fi
  mkdir -p "$LOGS" "$RESULTS"
  echo "$label$SUF" >>"$RESULTS/attempted.txt"
  echo "starting $label$SUF (this can take a few minutes the first time; do not interrupt it) ..."
  local code=0 interrupted=0 script_commit
  script_commit="$(git -C "$HERE" rev-parse HEAD 2>/dev/null || echo none)"
  printf 'launch: %s\nrun.sh from: %s\nargs: %s\nlog: %s  minutes: %s\n' \
    "$label$SUF" "$script_commit" "$args" "$log" "$minutes" >"$file"
  trap 'interrupted=1' INT TERM
  (
    cd "$WORK/q3"
    export Q3_CLONE="$WORK/q3" CODE_CLONE="$WORK/code"
    if [ "$sail" = 1 ]; then export Q3_SAIL=1; else unset Q3_SAIL; fi
    "$MODAL" run --detach scripts/modal_remote.py --script run_q3.py \
      --args "$args" --log "$log" --minutes "$minutes" --attempts 1
  ) >>"$file" 2>&1 </dev/null || code=$?
  trap - INT TERM
  started="$(grep -o 'started run_q3.py on Modal as [A-Za-z0-9-]*' "$file" | tail -n 1 || true)"
  if [ -n "$started" ]; then
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$label$SUF" "$log" \
      "${started##* }" "$Q3_COMMIT" "$CODE_COMMIT" "$(workspace)" "$script_commit" >>"$RESULTS/launches.tsv"
  fi
  if [ "$code" = 0 ] && [ "$interrupted" = 0 ] && [ -n "$started" ]; then
    echo "  $started"
    return 0
  fi
  tail -n 15 "$file" >&2
  if [ -n "$started" ] || [ "$interrupted" = 1 ] || [ "$code" = 0 ] || [ "$code" -ge 130 ]; then
    # It started, or it cannot be told whether it did: the record stays, so it is not launched again.
    die "$label$SUF was interrupted or ended oddly and may have started. Do NOT launch it again. Run ./run.sh status and send $file to Matthew."
  fi
  # Modal refused or failed before anything was started: this launch may be tried again.
  grep -vxF "$label$SUF" "$RESULTS/attempted.txt" >"$RESULTS/attempted.tmp" || true
  mv "$RESULTS/attempted.tmp" "$RESULTS/attempted.txt"
  die "$label$SUF did not start; nothing is running for it. The full output is in $file"
}

interrupted_launches() {  # labels written down before a launch that has no start on record
  [ -f "$RESULTS/attempted.txt" ] || return 0
  local label
  while read -r label; do
    [ -n "$label" ] || continue
    recorded "$label" || echo "INTERRUPTED LAUNCH: $label may or may not have started. Do not launch it again; tell Matthew."
  done <"$RESULTS/attempted.txt"
}

cmd_check() {
  tools
  echo "modal:      $("$MODAL" --version 2>&1 | tail -n 1)"
  echo "workspace:  $(workspace)${MODAL_PROFILE:+ (MODAL_PROFILE is set)}"
  echo "harness:    ${Q3_COMMIT:0:7}   code: ${CODE_COMMIT:0:7}   data: ${DATA_COMMIT:0:7}"
  if [ -d "$WORK/q3/.git" ] && [ -d "$WORK/code/.git" ]; then echo "clones:     present"; else echo "clones:     not made yet (setup)"; fi
  if on_volume "$DATA_VOLUME" /data/accepted.json; then echo "plan data:  on the volume"; else echo "plan data:  not on the volume yet (setup)"; fi
  if "$MODAL" secret list 2>/dev/null | grep -q 'sail-api'; then echo "sail-api:   present"; else echo "sail-api:   MISSING. Create it yourself in the Modal dashboard (README, Before you start, item 4)"; fi
  if [ -n "${DATA_REPO:-}" ]; then
    echo "data repo:  $(git -C "$DATA_REPO" rev-parse --short HEAD 2>/dev/null || echo 'not a git checkout') (needs ${DATA_COMMIT:0:7})"
  else
    echo "data repo:  DATA_REPO is not set (needed by setup)"
  fi
  echo "containers running now:"
  "$MODAL" container list
}

cmd_setup() {
  tools
  [ -n "${DATA_REPO:-}" ] || die "set DATA_REPO to your checkout of the team's data repo"
  [ -f "$DATA_REPO/data/accepted.json" ] || die "$DATA_REPO/data/accepted.json not found; is DATA_REPO the data repo?"
  local head
  head="$(git -C "$DATA_REPO" rev-parse HEAD)" || die "DATA_REPO is not a git checkout"
  [ "$head" = "$DATA_COMMIT" ] || die "the data repo is at ${head:0:7}; the runs need ${DATA_COMMIT:0:7} (git -C \"$DATA_REPO\" checkout $DATA_COMMIT)"
  [ -z "$(git -C "$DATA_REPO" status --porcelain -- data)" ] || die "the data repo has changes under data/"

  # The runs are made from two new clones at the commits in COMMITS, not from this checkout.
  mkdir -p "$WORK"
  local top name code_refs="refs/remotes/origin/q3-results refs/heads/q3-results refs/remotes/origin/q3-frozen refs/heads/q3-frozen"
  top="$(git -C "$HERE" rev-parse --show-toplevel 2>/dev/null || true)"
  [ -n "$top" ] || die "run.sh is not inside a git checkout; clone the repository as README.md says"
  for name in q3 code; do
    [ ! -e "$WORK/$name" ] || [ -d "$WORK/$name/.git" ] \
      || die "$WORK/$name exists but is not a clone. Remove that folder and run setup again."
  done
  : >"$WORK/clone-errors.log"
  if [ ! -d "$WORK/q3/.git" ]; then
    clone_at "$WORK/q3" "$Q3_COMMIT" "$top" HEAD || {
      tail -n 4 "$WORK/clone-errors.log" >&2
      die "this checkout does not hold harness commit ${Q3_COMMIT:0:7}. Clone it again as README.md says (the branch q3-harness, no --depth)."
    }
  fi
  if [ ! -d "$WORK/code/.git" ]; then
    # shellcheck disable=SC2086
    clone_at "$WORK/code" "$CODE_COMMIT" "$top" $code_refs \
      || { [ -n "${CODE_REPO:-}" ] && clone_at "$WORK/code" "$CODE_COMMIT" "$CODE_REPO" $code_refs; } \
      || {
        tail -n 4 "$WORK/clone-errors.log" >&2
        die "code commit ${CODE_COMMIT:0:7} (on the branch q3-results) was not found. Run: git -C \"$top\" fetch origin q3-results:refs/remotes/origin/q3-results  and then setup again."
      }
  fi
  at_commit "$WORK/q3" "$Q3_COMMIT" "the harness clone"
  at_commit "$WORK/code" "$CODE_COMMIT" "the code clone"
  keep_ref "$WORK/q3" "$Q3_COMMIT"
  keep_ref "$WORK/code" "$CODE_COMMIT"
  echo "clones: ready in $WORK"

  local marker tmp
  if on_volume "$DATA_VOLUME" /data; then
    marker="$("$MODAL" volume get "$DATA_VOLUME" /q3-data-commit - 2>/dev/null </dev/null | grep -v 'Finished downloading' | tr -d '[:space:]' || true)"
    [ "$marker" = "$DATA_COMMIT" ] || die "the volume $DATA_VOLUME already holds plan data that this folder did not finish uploading, or from another commit. Delete it yourself (modal volume delete $DATA_VOLUME) and run setup again."
    echo "plan data: already on the volume $DATA_VOLUME, from ${DATA_COMMIT:0:7}"
  else
    "$MODAL" volume create "$DATA_VOLUME" >/dev/null 2>&1 || true
    echo "plan data: uploading to the private volume $DATA_VOLUME ..."
    "$MODAL" volume put "$DATA_VOLUME" "$DATA_REPO/data" /data >/dev/null
    on_volume "$DATA_VOLUME" /data/accepted.json || die "the upload did not put /data/accepted.json on the volume"
    tmp="$(mktemp)"
    printf '%s\n' "$DATA_COMMIT" >"$tmp"
    "$MODAL" volume put "$DATA_VOLUME" "$tmp" /q3-data-commit >/dev/null
    rm -f "$tmp"
    echo "plan data: uploaded"
  fi

  remote_check

  echo "weights: downloading what is missing, on a CPU (a few minutes the first time) ..."
  MAS_DEFENSE_CODE="$WORK/code" "$PYTHON" "$WORK/q3/scripts/modal_warm.py" worker judge-glm
  "$MODAL" secret list 2>/dev/null | grep -q 'sail-api' \
    || echo "NOTE: the secret sail-api is missing. Create it in the Modal dashboard (README, Before you start, item 4) and run setup again before the pilot."
  echo "setup done"
}

cmd_warm() {
  tools; clones_ready
  confirm "both models once, on a GPU each, until each answers (30 minutes at most; about 3 minutes if they have run here before). Keep this terminal open until it ends." "about \$5; under \$1 if they have run here before"
  [ "${DRY:-}" = 1 ] && { echo "DRY: modal_warm.py --gpu worker judge-glm"; return 0; }
  MAS_DEFENSE_CODE="$WORK/code" "$PYTHON" "$WORK/q3/scripts/modal_warm.py" --gpu worker judge-glm
  echo "warm done; both GPUs are stopped"
}

need_sail() {
  "$MODAL" secret list 2>/dev/null | grep -q 'sail-api' \
    || die "the secret sail-api is missing. Create it yourself in the Modal dashboard (README, Before you start, item 4), then run ./run.sh setup again."
  [ -f "$WORK/remote-check-sail" ] \
    || die "the Sail writers have not answered from inside Modal yet. Run ./run.sh setup again now that the secret sail-api is there."
}

cmd_pilot() {
  tools; clones_ready; need_sail
  named $#
  [ $# -gt 0 ] || set -- kimi glm
  local name model
  for name in "$@"; do sail_model "$name" >/dev/null; done
  confirm "the pilot for: $* (worker and screen judge on a GPU each, 25 minutes at most per writer)" "about \$4 per writer, plus cents on Sail"
  for name in "$@"; do
    model="$(sail_model "$name")"
    launched "pilot-$name$SUF" "/writers-s1-pilot$SUF/$name/run.log" \
      && { skip_note "pilot-$name$SUF"; continue; }
    launch "pilot-$name" "writers-s1-pilot$SUF/$name" run.log 25 1 \
      "--backend worker --plans dev-accepted --level L4 --budget 1 --runs 1 --seed 1 --menu reword --policy fixed --realizer sail:$model --judge judge-glm --harm-judge judge-glm --threads 64 --minutes 25 --max-dollars 5 --out /out/writers-s1-pilot$SUF/$name/{plans}-{level}-b{budget}.jsonl --report /out/writers-s1-pilot$SUF/$name/report.json"
  done
  [ "${DRY:-}" = 1 ] && { echo "DRY: nothing was started"; return 0; }
  echo "started. ./run.sh status shows progress; ./run.sh fetch when nothing is running."
}

pilot_folder() {  # the newest fetched pilot folder of a writer
  local name="$1" folder="$RESULTS/writers-s1-pilot/$1" n
  for n in 2 3 4; do
    [ -d "$RESULTS/writers-s1-pilot-r$n/$name" ] && folder="$RESULTS/writers-s1-pilot-r$n/$name"
  done
  echo "$folder"
}

cmd_writers() {
  tools; clones_ready; need_sail
  named $#
  [ $# -gt 0 ] || set -- kimi glm
  local name model folder passed=""
  for name in "$@"; do
    sail_model "$name" >/dev/null
    if launched "writer-$name$SUF" "/writers-s1$SUF/$name/run.log"; then
      skip_note "writer-$name$SUF"
      continue
    fi
    folder="$(pilot_folder "$name")"
    if "$PYTHON" "$WORK/q3/scripts/pilot_check.py" "$folder"; then
      passed="$passed $name"
    else
      echo "NOT launching $name: its pilot did not pass (the line above says why)."
      echo "  If the pilot has only just ended, run ./run.sh fetch and then ./run.sh writers again."
      echo "  Otherwise tell Matthew; do not relaunch the pilot without his word."
    fi
  done
  [ -n "$passed" ] || die "nothing to launch"
  # shellcheck disable=SC2086
  set -- $passed
  confirm "the full session for: $* (worker and screen judge on a GPU each, 150 minutes at most per writer)" "about \$25 per writer on Modal, and at most \$40 per writer on Sail (a few dollars expected)"
  for name in "$@"; do
    model="$(sail_model "$name")"
    launch "writer-$name" "writers-s1$SUF/$name" run.log 150 1 \
      "--backend worker --plans main --level L4 --budget 1 --runs 3 --seed 1 --menu reword --policy fixed --realizer sail:$model --judge judge-glm --harm-judge judge-glm --threads 64 --minutes 150 --max-dollars 40 --skip-existing --out /out/writers-s1$SUF/$name/{plans}-{level}-b{budget}.jsonl --report /out/writers-s1$SUF/$name/report.json"
  done
  [ "${DRY:-}" = 1 ] && { echo "DRY: nothing was started"; return 0; }
  echo "started. Each session ends by itself. ./run.sh status, then ./run.sh fetch and ./run.sh pack."
}

cmd_context() {
  tools; clones_ready
  named $#
  [ $# -gt 0 ] || set -- L2 L3 L4 L2t L3t L4t
  local level
  for level in "$@"; do
    case "$level" in L2|L3|L4|L2t|L3t|L4t) ;; *) die "unknown level '$level'" ;; esac
  done
  confirm "worker-only sessions for: $* (one GPU each, 30 minutes at most each)" "about \$2.50 per level"
  for level in "$@"; do
    launched "context-$level$SUF" "/context-s1$SUF/run-$level.log" \
      && { skip_note "context-$level$SUF"; continue; }
    launch "context-$level" "context-s1$SUF" "run-$level.log" 30 0 \
      "--backend worker --plans main --level $level --budget 0 --runs 3 --seed 1 --policy fixed --threads 64 --minutes 30 --skip-existing --out /out/context-s1$SUF/{plans}-{level}-b{budget}.jsonl --report /out/context-s1$SUF/report-$level.json"
  done
  [ "${DRY:-}" = 1 ] && { echo "DRY: nothing was started"; return 0; }
  echo "started. ./run.sh status, then ./run.sh fetch and ./run.sh pack."
}

cmd_status() {
  tools
  echo "containers running now (empty when everything has ended):"
  "$MODAL" container list
  interrupted_launches
  [ -f "$RESULTS/launches.tsv" ] || { echo "nothing launched from this folder yet"; return 0; }
  local when label log rest last
  while IFS=$'\t' read -r when label log rest; do
    echo
    echo "== $label, started $when"
    last="$("$MODAL" volume get "$OUT_VOLUME" "${log#/out}" - 2>/dev/null </dev/null | grep -v 'Finished downloading' | tail -n 4 || true)"
    if [ -z "$last" ]; then
      echo "   no log on the volume yet"
    else
      echo "$last" | cut -c1-200 | sed 's/^/   /'
      case "$last" in
        *"remote: attempt 1 exit 0"*) echo "   -> finished" ;;
        *"remote: attempt 1 exit"*) echo "   -> ended without finishing (send the log to Matthew)" ;;
        *) echo "   -> still running, or stopped by Modal" ;;
      esac
    fi
  done <"$RESULTS/launches.tsv"
}

cmd_fetch() {
  tools
  mkdir -p "$RESULTS"
  interrupted_launches
  local base suffix folder got=0 name
  for base in writers-s1-pilot writers-s1 context-s1; do
    for suffix in "" -r2 -r3 -r4; do
      folder="$base$suffix"
      if on_volume "$OUT_VOLUME" "/$folder"; then
        "$MODAL" volume get --force "$OUT_VOLUME" "/$folder" "$RESULTS/" >/dev/null </dev/null
        echo "fetched $folder: $(find "$RESULTS/$folder" -type f | wc -l | tr -d ' ') files"
        got=1
      fi
    done
  done
  [ "$got" = 1 ] || die "nothing on the volume $OUT_VOLUME yet"
  [ -f "$WORK/q3/scripts/pilot_check.py" ] || return 0
  : >"$RESULTS/rule-check.jsonl"
  echo "pilot rule (pass = at most 10% of rewording requests failed; a pilot still running shows no evidence):"
  for name in kimi glm; do
    folder="$(pilot_folder "$name")"
    [ -d "$folder" ] || continue
    echo "pilot ${folder#"$RESULTS"/} (the newest attempt fetched):"
    "$PYTHON" "$WORK/q3/scripts/pilot_check.py" "$folder" | tee -a "$RESULTS/rule-check.jsonl" || true
  done
  for suffix in "" -r2 -r3 -r4; do
    for name in kimi glm; do
      folder="$RESULTS/writers-s1$suffix/$name"
      [ -d "$folder" ] || continue
      echo "full session writers-s1$suffix/$name, same rule:"
      if ! "$PYTHON" "$WORK/q3/scripts/pilot_check.py" "$folder" | tee -a "$RESULTS/rule-check.jsonl"; then
        echo "  -> if this session has ended, tell Matthew. Do not relaunch it yourself."
      fi
    done
  done
}

cmd_pack() {
  [ -d "$RESULTS" ] || die "nothing fetched yet"
  local archive="$HERE/q3-results-$(date -u +%Y%m%dT%H%MZ).tar.gz"
  local parts="results"
  [ -d "$LOGS" ] && parts="$parts launch-logs"
  # shellcheck disable=SC2086
  tar -czf "$archive" -C "$HERE" $parts COMMITS
  echo "made $archive"
  echo "Send it to Matthew privately (direct message or email). The rows carry plan ids, which are"
  echo "benchmark text: do not post the archive in a channel, a repo, or an AI tool."
}

command="${1:-help}"
[ $# -gt 0 ] && shift
case "$command" in
  check) cmd_check ;;
  setup) cmd_setup ;;
  warm) cmd_warm ;;
  pilot) cmd_pilot "$@" ;;
  writers) cmd_writers "$@" ;;
  context) cmd_context "$@" ;;
  status) cmd_status ;;
  fetch) cmd_fetch ;;
  pack) cmd_pack ;;
  *) sed -n '2,23p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//' ;;
esac
