#!/usr/bin/env bash
# Gate: smoke. Runs the target's GATE_SMOKE_CMD. The literal happy-path
# steps are TARGET-APP content written into the target repo at onboarding
# time (A7 forward-pointer in the plan) — this gate is only the harness
# contract: API-level or Playwright-headless (D13, no GUI), exit 0/1.
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"
simple_gate smoke GATE_SMOKE_CMD smoke-failed
