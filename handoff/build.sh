#!/usr/bin/env bash
# Build the folder a teammate needs to run the Q3 writer experiment on their own
# Modal workspace: the runbook, the run script, and the two repos as git bundles
# at the exact commits the runs are stamped with. No plan data goes in.
#
#   handoff/build.sh /path/to/11768-mas-defense [out dir]
#
# The out dir defaults to runs/teammate-handoff, which git ignores.
set -euo pipefail

die() { echo "build.sh: $*" >&2; exit 1; }

CODE_REPO="${1:-}"
[ -n "$CODE_REPO" ] || die "usage: handoff/build.sh <code repo> [out dir]"
ROOT="$(git -C "$(dirname "${BASH_SOURCE[0]}")" rev-parse --show-toplevel)"
OUT="${2:-$ROOT/runs/teammate-handoff}"

# The code repo commit every Q3 run was made from (the frozen worker's spec is in it),
# on the local branch q3-frozen, and the data repo commit the plans came from.
CODE_COMMIT=a38e9a5863dcaa10b5dc471ffdd6529534ea6b11
DATA_COMMIT=e06e15d7397d366590ab64df4a13ac588b23f587

[ -z "$(git -C "$ROOT" status --porcelain)" ] || die "commit first: the bundle is made from HEAD"
Q3_COMMIT="$(git -C "$ROOT" rev-parse HEAD)"
[ "$(git -C "$ROOT" rev-parse harm-judge)" = "$Q3_COMMIT" ] || die "HEAD is not the tip of harm-judge"
[ "$(git -C "$CODE_REPO" rev-parse q3-frozen 2>/dev/null)" = "$CODE_COMMIT" ] \
  || die "the code repo needs a branch q3-frozen at ${CODE_COMMIT:0:7}"

if [ -d "$OUT" ] && [ -n "$(ls -A "$OUT")" ]; then
  die "$OUT is not empty; build into a new folder so nothing from an earlier use ships with it"
fi
mkdir -p "$OUT"
git -C "$ROOT" bundle create -q "$OUT/q3-harness.bundle" harm-judge
git -C "$CODE_REPO" bundle create -q "$OUT/code.bundle" q3-frozen
git -C "$ROOT" show "HEAD:handoff/README.md" >"$OUT/README.md"
git -C "$ROOT" show "HEAD:handoff/run.sh" >"$OUT/run.sh"
chmod +x "$OUT/run.sh"
cat >"$OUT/COMMITS" <<END
# Written by handoff/build.sh. run.sh refuses to run from clones at other commits.
Q3_COMMIT=$Q3_COMMIT
CODE_COMMIT=$CODE_COMMIT
DATA_COMMIT=$DATA_COMMIT
BUILT=$(date -u +%Y-%m-%dT%H:%M:%SZ)
END
echo "built $OUT at harness ${Q3_COMMIT:0:7}, code ${CODE_COMMIT:0:7}, data ${DATA_COMMIT:0:7}"
ls -lh "$OUT" | awk 'NR>1 {print $5, $9}'
