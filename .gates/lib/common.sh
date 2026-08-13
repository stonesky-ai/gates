# Shared gate plumbing. Sourced by every gate script — never executed.
#
# The contract every gate honors (SCHEMA.md is the authoritative copy):
#   - exit 0 on pass, 1 on fail
#   - write gate-results/<gate>.json (factory.gate/v1) via lib/emit.py
#   - write gate-results/<gate>.log with the wrapped command's full output
#   - a missing required config key is a TERMINAL "unconfigured" failure,
#     never a silent pass — a gate nobody configured must be loud about it
#
# JSON never comes out of bash string interpolation: emit.py owns
# serialization, failures travel as a TSV file (code \t message \t path \t
# line), so a quote in a test name can't corrupt a result.

GATES_LIB_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GATES_DIR="$(dirname "$GATES_LIB_DIR")"
REPO_ROOT="$(git rev-parse --show-toplevel)"
RESULTS_DIR="${GATE_RESULTS_DIR:-$REPO_ROOT/gate-results}"

# Per-target config. set -a so keys like COVERAGE_MIN are visible to the
# commands gates.env composes (e.g. --cov-fail-under=$COVERAGE_MIN).
if [[ -f "$REPO_ROOT/.factory/gates.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$REPO_ROOT/.factory/gates.env"
  set +a
fi

mkdir -p "$RESULTS_DIR"

_emit() { python3 "$GATES_LIB_DIR/emit.py" "$@"; }

_now() { python3 -c 'import time; print(f"{time.monotonic():.3f}")'; }

# gate_fail_unconfigured <gate> <missing-var>
# The terminal reject for a gate whose required config key is absent.
gate_fail_unconfigured() {
  local gate=$1 var=$2 tsv="$RESULTS_DIR/.failures.$gate.tsv"
  printf 'unconfigured\t%s is not set in .factory/gates.env\t\t\n' "$var" > "$tsv"
  _emit gate --gate "$gate" --verdict fail --class terminal \
    --cmd "" --duration 0 --failures-file "$tsv" \
    --out "$RESULTS_DIR/$gate.json"
  rm -f "$tsv"
  echo "GATE $gate: FAIL (terminal: $var unconfigured)" >&2
}

# simple_gate <gate> <config-var> <failure-code>
# The whole life of a typical gate: require the config key, run the command,
# capture output to <gate>.log, emit pass or a retryable fail.
simple_gate() {
  local gate=$1 var=$2 code=$3
  local cmd="${!var:-}"
  if [[ -z "$cmd" ]]; then
    gate_fail_unconfigured "$gate" "$var"
    return 1
  fi

  local log="$RESULTS_DIR/$gate.log" t0 t1 rc
  t0=$(_now)
  ( cd "$REPO_ROOT" && bash -c "$cmd" ) >"$log" 2>&1
  rc=$?
  t1=$(_now)
  local dur
  dur=$(python3 -c "print(f'{$t1 - $t0:.3f}')")

  if [[ $rc -eq 0 ]]; then
    _emit gate --gate "$gate" --verdict pass \
      --cmd "$cmd" --duration "$dur" --out "$RESULTS_DIR/$gate.json"
    echo "GATE $gate: pass (${dur}s)"
    return 0
  fi

  local tsv="$RESULTS_DIR/.failures.$gate.tsv"
  printf '%s\tcommand exited %s (full output: gate-results/%s.log)\t\t\n' \
    "$code" "$rc" "$gate" > "$tsv"
  _emit gate --gate "$gate" --verdict fail --class retryable \
    --cmd "$cmd" --duration "$dur" --failures-file "$tsv" \
    --meta "exit_code=$rc" --out "$RESULTS_DIR/$gate.json"
  rm -f "$tsv"
  echo "GATE $gate: FAIL (retryable, exit $rc, ${dur}s) — see $log" >&2
  return 1
}
