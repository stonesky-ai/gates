#!/usr/bin/env bash
# Gate: typecheck. Runs the target's GATE_TYPECHECK_CMD; exit 0/1 + JSON.
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"
simple_gate typecheck GATE_TYPECHECK_CMD typecheck-failed
