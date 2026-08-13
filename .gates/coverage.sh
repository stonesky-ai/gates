#!/usr/bin/env bash
# Gate: coverage. The threshold lives in COVERAGE_MIN and gates.env composes
# it into the command (e.g. --cov-fail-under=$COVERAGE_MIN) — the command
# itself must exit non-zero under threshold; this gate stays tool-agnostic.
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"
if [[ -z "${COVERAGE_MIN:-}" ]]; then
  gate_fail_unconfigured coverage COVERAGE_MIN
  exit 1
fi
simple_gate coverage GATE_COVERAGE_CMD coverage-below-threshold
