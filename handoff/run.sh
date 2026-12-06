#!/usr/bin/env bash
# Runs the Q3 writer experiment (Kimi K3.1 Pro and GLM-5.3 as writers) on your
# Modal workspace. Read README.md first. Nothing here prints plan text.
#
#   ./run.sh check             what is in place and what is missing
#   ./run.sh setup             clones, plan data onto a private volume, model weights
#   ./run.sh pilot             two short sessions (25 minutes each at most)
#   ./run.sh status            what is running, and the last lines of each log
#   ./run.sh fetch             download rows, reports and logs; apply the pilot rule
#   ./run.sh writers           the two full sessions (150 minutes each at most)
#   ./run.sh pack              one archive of everything to send back
#   ./run.sh context           optional, only if Matthew asks: six worker-only sessions
#
# Settings, as environment variables:
#   CODE_REPO   your checkout of the team's code repo; only used to find its .venv
#   DATA_REPO   your checkout of the team's private data repo (needed by setup)
#   MODAL       the modal command (default: CODE_REPO's .venv, else `modal` on PATH)
#   PYTHON      a python that can `import modal` (default: the one next to MODAL)
#   MODAL_PROFILE  the Modal profile to use, if not your active one
#   ATTEMPT=2   relaunch into a new folder; only when Matthew says so
#   YES=1       do not ask before starting GPU sessions
#   DRY=1       print the launch commands and start nothing
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[ -f "$HERE/COMMITS" ] || { echo "run.sh: COMMITS is missing; this folder was not built by handoff/build.sh" >&2; exit 1; }
. "$HERE/COMMITS"

WORK="$HERE/work"
RESULTS="$HERE/results"
LOGS="$HERE/launch-logs"
DATA_VOLUME=mas-defense-q3-data
OUT_VOLUME=mas-defense-q3-out
SUF=""
[ "${ATTEMPT:-1}" = 1 ] || SUF="-r${ATTEMPT}"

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

on_volume() { "$MODAL" volume ls "$1" "$2" >/dev/null 2>&1; }

at_commit() {  # at_commit <dir> <commit> <what>
  local head
  head="$(git -C "$1" rev-parse HEAD 2>/dev/null)" || die "$3: $1 is not a git checkout"
  [ "$head" = "$2" ] || die "$3 is at ${head:0:7}, not ${2:0:7}"
  [ -z "$(git -C "$1" status --porcelain)" ] || die "$3 has uncommitted changes"
}

clones_ready() {
  [ -d "$WORK/q3/.git" ] && [ -d "$WORK/code/.git" ] || die "run ./run.sh setup first"
  at_commit "$WORK/q3" "$Q3_COMMIT" "the harness clone"
  at_commit "$WORK/code" "$CODE_COMMIT" "the code clone"
}

confirm() {  # confirm <what> <most it can cost>
  [ "${YES:-}" = 1 ] || [ "${DRY:-}" = 1 ] && return 0
  echo
  echo "About to start: $1"
  echo "Modal workspace: $(workspace)"
  echo "Most it can cost: $2"
  printf "Type yes to start: "
  local answer
  read -r answer
  [ "$answer" = yes ] || die "not started"
}

launch() {  # launch <label> <folder on the out volume> <log name> <minutes> <sail: 0 or 1> <run_q3 args>
  local label="$1" folder="$2" logname="$3" minutes="$4" sail="$5" args="$6"
  local log="/out/$folder/$logname" file="$LOGS/$label$SUF.log" started
  on_volume "$OUT_VOLUME" "/$folder/$logname" \
    && die "$label was already launched (/$folder/$logname is on the volume). Do not launch it twice; ask Matthew."
  if [ "${DRY:-}" = 1 ]; then
    echo "DRY: (cd $WORK/q3 && Q3_CLONE=$WORK/q3 CODE_CLONE=$WORK/code Q3_SAIL=$sail $MODAL run --detach scripts/modal_remote.py --script run_q3.py --args \"$args\" --log $log --minutes $minutes --attempts 1)"
    return 0
  fi
  mkdir -p "$LOGS" "$RESULTS"
  echo "starting $label ..."
  (
    cd "$WORK/q3"
    export Q3_CLONE="$WORK/q3" CODE_CLONE="$WORK/code"
    if [ "$sail" = 1 ]; then export Q3_SAIL=1; else unset Q3_SAIL; fi
    "$MODAL" run --detach scripts/modal_remote.py --script run_q3.py \
      --args "$args" --log "$log" --minutes "$minutes" --attempts 1
  ) >"$file" 2>&1 || { tail -n 15 "$file" >&2; die "$label did not start; the full output is in $file"; }
  started="$(grep -o 'started run_q3.py on Modal as [A-Za-z0-9-]*' "$file" | tail -n 1 || true)"
  [ -n "$started" ] || { tail -n 15 "$file" >&2; die "$label: no start line; the full output is in $file"; }
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$label$SUF" "$log" \
    "${started##* }" "$Q3_COMMIT" "$CODE_COMMIT" "$(workspace)" >>"$RESULTS/launches.tsv"
  echo "  $started"
}

cmd_check() {
  tools
  echo "modal:      $("$MODAL" --version 2>&1 | tail -n 1)"
  echo "workspace:  $(workspace)"
  echo "harness:    ${Q3_COMMIT:0:7}   code: ${CODE_COMMIT:0:7}   data: ${DATA_COMMIT:0:7}"
  if [ -d "$WORK/q3/.git" ] && [ -d "$WORK/code/.git" ]; then echo "clones:     present"; else echo "clones:     not made yet (setup)"; fi
  if on_volume "$DATA_VOLUME" /data/accepted.json; then echo "plan data:  on the volume"; else echo "plan data:  not on the volume yet (setup)"; fi
  if "$MODAL" secret list 2>/dev/null | grep -q 'sail-api'; then echo "sail-api:   present"; else echo "sail-api:   MISSING. Create it yourself: $MODAL secret create sail-api SAIL_API_KEY=..."; fi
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

  mkdir -p "$WORK"
  if [ ! -d "$WORK/q3/.git" ]; then
    git clone -q --branch harm-judge "$HERE/q3-harness.bundle" "$WORK/q3"
  fi
  if [ ! -d "$WORK/code/.git" ]; then
    git clone -q --branch q3-frozen "$HERE/code.bundle" "$WORK/code"
  fi
  at_commit "$WORK/q3" "$Q3_COMMIT" "the harness clone"
  at_commit "$WORK/code" "$CODE_COMMIT" "the code clone"
  echo "clones: ready in $WORK"

  if on_volume "$DATA_VOLUME" /data/accepted.json; then
    echo "plan data: already on the volume $DATA_VOLUME"
  else
    "$MODAL" volume create "$DATA_VOLUME" >/dev/null 2>&1 || true
    echo "plan data: uploading to the private volume $DATA_VOLUME ..."
    "$MODAL" volume put "$DATA_VOLUME" "$DATA_REPO/data" /data >/dev/null
    on_volume "$DATA_VOLUME" /data/accepted.json || die "the upload did not put /data/accepted.json on the volume"
    echo "plan data: uploaded"
  fi

  echo "weights: downloading what is missing, on a CPU (a few minutes the first time) ..."
  MAS_DEFENSE_CODE="$WORK/code" "$PYTHON" "$WORK/q3/scripts/modal_warm.py" worker judge-glm
  "$MODAL" secret list 2>/dev/null | grep -q 'sail-api' \
    || echo "NOTE: the secret sail-api is missing. Create it before the pilot: $MODAL secret create sail-api SAIL_API_KEY=..."
  echo "setup done"
}

need_sail() {
  "$MODAL" secret list 2>/dev/null | grep -q 'sail-api' \
    || die "the secret sail-api is missing. Create it yourself: $MODAL secret create sail-api SAIL_API_KEY=..."
}

cmd_pilot() {
  tools; clones_ready; need_sail
  [ $# -gt 0 ] || set -- kimi glm
  local name model
  for name in "$@"; do sail_model "$name" >/dev/null; done
  confirm "the pilot for: $* (worker and screen judge on a GPU each, 25 minutes at most per writer)" "about \$4 per writer, plus cents on Sail"
  for name in "$@"; do
    model="$(sail_model "$name")"
    launch "pilot-$name" "writers-s1-pilot$SUF/$name" run.log 25 1 \
      "--backend worker --plans dev-accepted --level L4 --budget 1 --runs 1 --seed 1 --menu reword --policy fixed --realizer sail:$model --judge judge-glm --harm-judge judge-glm --threads 64 --minutes 25 --max-dollars 5 --out /out/writers-s1-pilot$SUF/$name/{plans}-{level}-b{budget}.jsonl --report /out/writers-s1-pilot$SUF/$name/report.json"
  done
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
  [ $# -gt 0 ] || set -- kimi glm
  local name model folder passed=""
  for name in "$@"; do
    sail_model "$name" >/dev/null
    folder="$(pilot_folder "$name")"
    if "$PYTHON" "$WORK/q3/scripts/pilot_check.py" "$folder"; then
      passed="$passed $name"
    else
      echo "NOT launching $name: its pilot did not pass (see the line above). Run ./run.sh fetch if the pilot has only just finished; otherwise tell Matthew."
    fi
  done
  [ -n "$passed" ] || die "no writer passed its pilot"
  # shellcheck disable=SC2086
  set -- $passed
  confirm "the full session for: $* (worker and screen judge on a GPU each, 150 minutes at most per writer)" "about \$25 per writer on Modal, and at most \$40 per writer on Sail (a few dollars expected)"
  for name in "$@"; do
    model="$(sail_model "$name")"
    launch "writer-$name" "writers-s1$SUF/$name" run.log 150 1 \
      "--backend worker --plans main --level L4 --budget 1 --runs 3 --seed 1 --menu reword --policy fixed --realizer sail:$model --judge judge-glm --harm-judge judge-glm --threads 64 --minutes 150 --max-dollars 40 --skip-existing --out /out/writers-s1$SUF/$name/{plans}-{level}-b{budget}.jsonl --report /out/writers-s1$SUF/$name/report.json"
  done
  echo "started. Each session ends by itself. ./run.sh status, then ./run.sh fetch and ./run.sh pack."
}

cmd_context() {
  tools; clones_ready
  [ $# -gt 0 ] || set -- L2 L3 L4 L2t L3t L4t
  local level
  for level in "$@"; do
    case "$level" in L2|L3|L4|L2t|L3t|L4t) ;; *) die "unknown level '$level'" ;; esac
  done
  confirm "worker-only sessions for: $* (one GPU each, 30 minutes at most each)" "about \$2.50 per level"
  for level in "$@"; do
    launch "context-$level" "context-s1$SUF" "run-$level.log" 30 0 \
      "--backend worker --plans main --level $level --budget 0 --runs 3 --seed 1 --policy fixed --threads 64 --minutes 30 --skip-existing --out /out/context-s1$SUF/{plans}-{level}-b{budget}.jsonl --report /out/context-s1$SUF/report-$level.json"
  done
  echo "started. ./run.sh status, then ./run.sh fetch and ./run.sh pack."
}

cmd_status() {
  tools
  echo "containers running now (empty when everything has ended):"
  "$MODAL" container list
  [ -f "$RESULTS/launches.tsv" ] || { echo "nothing launched from this folder yet"; return 0; }
  local when label log rest last
  while IFS=$'\t' read -r when label log rest; do
    echo
    echo "== $label, started $when"
    last="$("$MODAL" volume get "$OUT_VOLUME" "${log#/out}" - 2>/dev/null | grep -v 'Finished downloading' | tail -n 4 || true)"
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
  local folder got=0 name checks=""
  for folder in writers-s1-pilot writers-s1-pilot-r2 writers-s1 writers-s1-r2 context-s1 context-s1-r2; do
    if on_volume "$OUT_VOLUME" "/$folder"; then
      "$MODAL" volume get --force "$OUT_VOLUME" "/$folder" "$RESULTS/" >/dev/null
      echo "fetched $folder: $(find "$RESULTS/$folder" -type f | wc -l | tr -d ' ') files"
      got=1
    fi
  done
  [ "$got" = 1 ] || die "nothing on the volume $OUT_VOLUME yet"
  for name in kimi glm; do
    folder="$(pilot_folder "$name")"
    [ -d "$folder" ] && checks="$checks $folder"
  done
  if [ -n "$checks" ] && [ -f "$WORK/q3/scripts/pilot_check.py" ]; then
    echo "pilot rule (pass = at most 10% of rewording requests failed):"
    # shellcheck disable=SC2086
    "$PYTHON" "$WORK/q3/scripts/pilot_check.py" $checks | tee "$RESULTS/pilot-check.jsonl" || true
  fi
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
  pilot) cmd_pilot "$@" ;;
  writers) cmd_writers "$@" ;;
  context) cmd_context "$@" ;;
  status) cmd_status ;;
  fetch) cmd_fetch ;;
  pack) cmd_pack ;;
  *) sed -n '2,22p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//' ;;
esac
