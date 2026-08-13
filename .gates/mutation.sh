#!/usr/bin/env bash
# Gate: mutation. Matters specifically because agents write tests that pass
# against their own bugs — a weakened assertion keeps the suite green but
# lets mutants survive. MUTATION_MIN is the kill-rate floor; gates.env
# composes it into the command (the engine ships lib/mutscore.py as a
# mutmut-based reference implementation).
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"
if [[ -z "${MUTATION_MIN:-}" ]]; then
  gate_fail_unconfigured mutation MUTATION_MIN
  exit 1
fi
simple_gate mutation GATE_MUTATION_CMD mutation-below-threshold
