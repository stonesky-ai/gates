#!/usr/bin/env bash
# Gate orchestrator — the ONLY entry point CI calls. All ordering,
# short-circuit, and verdict logic lives here so the three workflow YAMLs
# stay thin shims that never need editing when a gate changes.
#
# Ordering contract (SCHEMA.md):
#   1. 00-protected-paths runs FIRST and ALONE — a hit stops everything
#      (A7 rule 2: the cheapest possible reject burns no CI minutes).
#   2. typecheck, lint, suite, coverage all run to completion even when an
#      earlier one fails — a retryable red should carry ALL failures, not
#      make the fixer discover them one CI round at a time.
#   3. mutation and smoke run only if suite passed: mutation scores on a red
#      suite are noise, smoke on a broken build wastes the slowest gate.
#
# Exit code: 0 iff verdict green — CI goes red with zero YAML logic.
set -uo pipefail

GATES_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(git rev-parse --show-toplevel)"
RESULTS_DIR="${GATE_RESULTS_DIR:-$REPO_ROOT/gate-results}"

rm -rf "$RESULTS_DIR"
mkdir -p "$RESULTS_DIR"

# ticket_id: branch factory/<id>/... first, then a Factory-Ticket: commit
# trailer, else "manual" (hand-runs, operator pushes).
branch="${GITHUB_REF_NAME:-$(git -C "$REPO_ROOT" branch --show-current 2>/dev/null || true)}"
if [[ "$branch" =~ ^factory/([^/]+)/ ]]; then
  ticket_id="${BASH_REMATCH[1]}"
else
  ticket_id="$(git -C "$REPO_ROOT" log -1 --format='%(trailers:key=Factory-Ticket,valueonly)' | head -1)"
  ticket_id="${ticket_id:-manual}"
fi
sha="$(git -C "$REPO_ROOT" rev-parse HEAD)"

summarize() {
  local skipped_args=()
  local s
  for s in "$@"; do skipped_args+=(--skipped "$s"); done
  python3 "$GATES_DIR/lib/emit.py" summarize --dir "$RESULTS_DIR" \
    --ticket-id "$ticket_id" --sha "$sha" "${skipped_args[@]}"
}

# --- Gate zero, first and alone ---------------------------------------------
if ! "$GATES_DIR/00-protected-paths.sh"; then
  summarize \
    "typecheck:short-circuit: protected-path hit" \
    "lint:short-circuit: protected-path hit" \
    "suite:short-circuit: protected-path hit" \
    "coverage:short-circuit: protected-path hit" \
    "mutation:short-circuit: protected-path hit" \
    "smoke:short-circuit: protected-path hit"
  exit 1
fi

# --- Collect-all tier --------------------------------------------------------
suite_ok=1
"$GATES_DIR/typecheck.sh" || true
"$GATES_DIR/lint.sh"      || true
"$GATES_DIR/suite.sh"     || suite_ok=0
"$GATES_DIR/coverage.sh"  || true

# --- Suite-dependent tier ----------------------------------------------------
skipped=()
if [[ $suite_ok -eq 1 ]]; then
  "$GATES_DIR/mutation.sh" || true
  "$GATES_DIR/smoke.sh"    || true
else
  skipped+=("mutation:suite failed" "smoke:suite failed")
fi

summarize "${skipped[@]}"
