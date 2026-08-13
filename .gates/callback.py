#!/usr/bin/env python3
"""Signed gate-result callback — the CI job's last step, always().

Reads gate-results/summary.json and POSTs {schema, ticket_id, sha, verdict,
failure_class, failures[]} + run metadata to FACTORY_CALLBACK_URL, signed
with HMAC-SHA256 over "<unix-ts>." + raw body (key: FACTORY_CALLBACK_SECRET).

Delivery NEVER changes the build's red/green: missing URL/secret is a clean
skip (the public GitHub-hosted lane's deliberate Phase 3 posture — GitHub
runners can't reach s1), and delivery failure after retries is a loud log
line but still exit 0. Phase 4's reconcile.py is the safety net for lost
callbacks; a CI job must not go red because the notification pipe was down.

stdlib only. Headers: X-Factory-Signature: sha256=<hex>, X-Factory-Timestamp,
X-Factory-Lane: p|w.
"""
import hashlib
import hmac
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request

TIMEOUT_S = 5
ATTEMPTS = 3


def main():
    url = os.environ.get("FACTORY_CALLBACK_URL", "")
    secret = os.environ.get("FACTORY_CALLBACK_SECRET", "")
    lane = os.environ.get("FACTORY_LANE", "")
    if not url or not secret:
        print("callback: FACTORY_CALLBACK_URL/SECRET not set — skipped "
              "(expected on the public GitHub-hosted lane)")
        return 0

    summary_path = pathlib.Path(
        os.environ.get("GATE_RESULTS_DIR", "gate-results")) / "summary.json"
    if not summary_path.exists():
        print(f"callback: {summary_path} missing — gates never ran? skipped",
              file=sys.stderr)
        return 0
    s = json.loads(summary_path.read_text())

    payload = {
        "schema": s["schema"],
        "ticket_id": s["ticket_id"],
        "sha": s["sha"],
        "verdict": s["verdict"],
        "failure_class": s["failure_class"],
        "failures": s["failures"],
        "run": {
            "repo": os.environ.get("GITHUB_REPOSITORY", ""),
            "ref": os.environ.get("GITHUB_REF_NAME", ""),
            "workflow_run_url": "{}/{}/actions/runs/{}".format(
                os.environ.get("GITHUB_SERVER_URL", "").rstrip("/"),
                os.environ.get("GITHUB_REPOSITORY", ""),
                os.environ.get("GITHUB_RUN_ID", ""),
            ),
            "duration_s": s["duration_s"],
        },
    }
    body = json.dumps(payload, separators=(",", ":")).encode()
    ts = str(int(time.time()))
    sig = hmac.new(secret.encode(), f"{ts}.".encode() + body,
                   hashlib.sha256).hexdigest()

    req = urllib.request.Request(url, data=body, method="POST", headers={
        "Content-Type": "application/json",
        "X-Factory-Signature": f"sha256={sig}",
        "X-Factory-Timestamp": ts,
        "X-Factory-Lane": lane,
    })

    for attempt in range(1, ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
                print(f"callback: delivered {s['verdict']} for {s['sha'][:12]} "
                      f"(HTTP {resp.status})")
                return 0
        except (urllib.error.URLError, OSError) as e:
            print(f"callback: attempt {attempt}/{ATTEMPTS} failed: {e}",
                  file=sys.stderr)
            if attempt < ATTEMPTS:
                time.sleep(2)

    print("callback: GAVE UP after retries — verdict was NOT delivered "
          "(build result unaffected by design)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
