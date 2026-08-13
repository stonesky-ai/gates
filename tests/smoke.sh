#!/usr/bin/env bash
# Happy-path smoke: start the API, hit /health and /add, verify the exact
# responses, shut down. This file is TARGET-owned content (the A7
# forward-pointer's "literal numbered steps") — in a real onboarding it
# names the app's actual user journey; here the journey is the mini-API's
# whole surface.
#
# Steps:
#   1. start fixtureapp.app on $SMOKE_PORT (default 8123), wait for /health
#   2. GET /health        -> {"status": "ok"}
#   3. GET /add?a=2&b=3   -> {"result": 5.0}
#   4. GET /add?a=x       -> HTTP 400
#   5. kill the server
set -euo pipefail

PORT="${SMOKE_PORT:-8123}"

python3 -m fixtureapp.app --port "$PORT" &
APP_PID=$!
trap 'kill "$APP_PID" 2>/dev/null || true' EXIT

for _ in $(seq 1 50); do
  curl -fsS "http://127.0.0.1:$PORT/health" >/dev/null 2>&1 && break
  sleep 0.1
done

health=$(curl -fsS "http://127.0.0.1:$PORT/health")
[[ "$health" == '{"status": "ok"}' ]] || { echo "smoke: bad /health: $health" >&2; exit 1; }

sum=$(curl -fsS "http://127.0.0.1:$PORT/add?a=2&b=3")
[[ "$sum" == '{"result": 5.0}' ]] || { echo "smoke: bad /add: $sum" >&2; exit 1; }

code=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$PORT/add?a=x&b=1")
[[ "$code" == 400 ]] || { echo "smoke: expected 400 for bad input, got $code" >&2; exit 1; }

echo "smoke: all steps green"
