#!/usr/bin/env bash
# Gate: suite. Runs the target's GATE_SUITE_CMD (the full test suite);
# exit 0/1 + JSON. mutation and smoke only run if this gate passed —
# mutation scores on a red suite are noise, smoke on a broken build wastes
# the slowest gate.
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"
simple_gate suite GATE_SUITE_CMD suite-failed
