#!/usr/bin/env bash
# Gate: lint. Runs the target's GATE_LINT_CMD; exit 0/1 + JSON.
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"
simple_gate lint GATE_LINT_CMD lint-failed
