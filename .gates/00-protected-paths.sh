#!/usr/bin/env bash
# Gate zero: protected paths. Runs FIRST, before every other gate, because a
# diff that was always going to be rejected shouldn't burn CI minutes or
# tokens finding that out (A7 rule 2). A hit is a TERMINAL reject — retrying
# cannot un-touch a protected file (A7 rule 3).
#
# Mechanics: git diff --name-only against merge-base(origin/$BASE_BRANCH,
# HEAD), matched by lib/protected.py against the union of the engine-owned
# list (.gates/protected-paths.default — the engine, its config, and the CI
# definitions protect THEMSELVES) and the target-owned list
# (.factory/protected-paths.txt).
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"

GATE=00-protected-paths

if [[ -z "${BASE_BRANCH:-}" ]]; then
  gate_fail_unconfigured "$GATE" BASE_BRANCH
  exit 1
fi

t0=$(_now)

# In CI the base branch may only exist as origin/<base>; hand-runs may have a
# local branch only. Try origin first, fall back to local.
base_ref="origin/$BASE_BRANCH"
git -C "$REPO_ROOT" rev-parse -q --verify "$base_ref" >/dev/null || base_ref="$BASE_BRANCH"

if ! merge_base=$(git -C "$REPO_ROOT" merge-base "$base_ref" HEAD 2>/dev/null); then
  tsv="$RESULTS_DIR/.failures.$GATE.tsv"
  printf 'unconfigured\tcannot resolve merge-base of %s and HEAD (shallow clone? wrong BASE_BRANCH?)\t\t\n' \
    "$base_ref" > "$tsv"
  _emit gate --gate "$GATE" --verdict fail --class terminal \
    --cmd "git merge-base $base_ref HEAD" --duration 0 \
    --failures-file "$tsv" --out "$RESULTS_DIR/$GATE.json"
  rm -f "$tsv"
  echo "GATE $GATE: FAIL (terminal: no merge-base with $base_ref)" >&2
  exit 1
fi

matches=$(git -C "$REPO_ROOT" diff --name-only "$merge_base" HEAD \
  | python3 "$GATES_LIB_DIR/protected.py" \
      "$GATES_DIR/protected-paths.default" \
      "$REPO_ROOT/.factory/protected-paths.txt") && rc=0 || rc=$?
t1=$(_now)
dur=$(python3 -c "print(f'{$t1 - $t0:.3f}')")

if [[ $rc -eq 0 ]]; then
  _emit gate --gate "$GATE" --verdict pass \
    --cmd "git diff --name-only $merge_base HEAD | protected.py" \
    --duration "$dur" --out "$RESULTS_DIR/$GATE.json"
  echo "GATE $GATE: pass (${dur}s)"
  exit 0
fi

tsv="$RESULTS_DIR/.failures.$GATE.tsv"
while IFS=$'\t' read -r path pattern; do
  [[ -n "$path" ]] || continue
  printf 'protected-path\tprotected file touched (matched pattern: %s)\t%s\t\n' \
    "$pattern" "$path" >> "$tsv"
done <<< "$matches"

_emit gate --gate "$GATE" --verdict fail --class terminal \
  --cmd "git diff --name-only $merge_base HEAD | protected.py" \
  --duration "$dur" --failures-file "$tsv" --out "$RESULTS_DIR/$GATE.json"
rm -f "$tsv"
echo "GATE $GATE: FAIL (terminal: protected path touched, ${dur}s)" >&2
exit 1
