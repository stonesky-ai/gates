#!/usr/bin/env python3
"""Guaranteed-valid JSON emission for the gate suite.

Two subcommands:

  gate       — write one factory.gate/v1 result file. Failures arrive as a
               TSV file (code \\t message \\t path \\t line) so bash never
               string-builds JSON.
  summarize  — fold every gate JSON in --dir into factory.gate-summary/v1
               (summary.json), decide green/red and the run's failure_class,
               and exit 0 iff green — run.sh's exit code IS this exit code.

stdlib only: this runs inside the gate container and on the bare host, and
the chassis must not grow dependencies.
"""
import argparse
import json
import pathlib
import sys

GATE_SCHEMA = "factory.gate/v1"
SUMMARY_SCHEMA = "factory.gate-summary/v1"


def read_failures_tsv(path):
    failures = []
    for line in pathlib.Path(path).read_text().splitlines():
        if not line.strip():
            continue
        parts = (line.split("\t") + ["", "", "", ""])[:4]
        code, message, fpath, fline = parts
        failures.append({
            "code": code,
            "message": message,
            "path": fpath or None,
            "line": int(fline) if fline.strip().isdigit() else None,
        })
    return failures


def cmd_gate(args):
    failures = read_failures_tsv(args.failures_file) if args.failures_file else []
    meta = {}
    for kv in args.meta or []:
        k, _, v = kv.partition("=")
        try:
            meta[k] = json.loads(v)
        except (ValueError, json.JSONDecodeError):
            meta[k] = v
    doc = {
        "schema": GATE_SCHEMA,
        "gate": args.gate,
        "verdict": args.verdict,
        "class": args.cls if args.verdict == "fail" else None,
        "failures": failures,
        "cmd": args.cmd or None,
        "duration_s": float(args.duration),
        "meta": meta,
    }
    if args.verdict == "fail" and args.cls not in ("retryable", "terminal"):
        sys.exit(f"emit.py: fail verdict requires --class retryable|terminal, got {args.cls!r}")
    pathlib.Path(args.out).write_text(json.dumps(doc, indent=2) + "\n")
    return 0


def cmd_summarize(args):
    d = pathlib.Path(args.dir)
    gates_run, failures, durations = [], [], 0.0
    for f in sorted(d.glob("*.json")):
        if f.name == "summary.json":
            continue
        g = json.loads(f.read_text())
        gates_run.append(g["gate"])
        durations += g.get("duration_s") or 0.0
        for fl in g["failures"]:
            failures.append({
                "gate": g["gate"],
                "class": g["class"],
                "code": fl["code"],
                "message": fl["message"],
                "path": fl.get("path"),
                "line": fl.get("line"),
            })
    skipped = []
    for s in args.skipped or []:
        gate, _, reason = s.partition(":")
        skipped.append({"gate": gate, "reason": reason})

    verdict = "green" if not failures else "red"
    failure_class = None
    if failures:
        classes = {f["class"] for f in failures}
        failure_class = "terminal" if "terminal" in classes else "retryable"

    doc = {
        "schema": SUMMARY_SCHEMA,
        "ticket_id": args.ticket_id,
        "sha": args.sha,
        "verdict": verdict,
        "failure_class": failure_class,
        "gates_run": gates_run,
        "gates_skipped": skipped,
        "failures": failures,
        "duration_s": round(durations, 3),
        # Reserved for Phase 4's spec.json plumbing (A7 rule 1); always [] now.
        "invariants_checked": [],
    }
    (d / "summary.json").write_text(json.dumps(doc, indent=2) + "\n")
    print(f"gates: {verdict}"
          + (f" ({failure_class})" if failure_class else "")
          + f" — {len(gates_run)} run, {len(skipped)} skipped, {len(failures)} failure(s)")
    return 0 if verdict == "green" else 1


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("gate")
    g.add_argument("--gate", required=True)
    g.add_argument("--verdict", required=True, choices=["pass", "fail"])
    g.add_argument("--class", dest="cls")
    g.add_argument("--cmd", default="")
    g.add_argument("--duration", default="0")
    g.add_argument("--failures-file")
    g.add_argument("--meta", action="append")
    g.add_argument("--out", required=True)
    g.set_defaults(fn=cmd_gate)

    s = sub.add_parser("summarize")
    s.add_argument("--dir", required=True)
    s.add_argument("--ticket-id", required=True)
    s.add_argument("--sha", required=True)
    s.add_argument("--skipped", action="append", help="gate:reason, repeatable")
    s.set_defaults(fn=cmd_summarize)

    args = p.parse_args()
    sys.exit(args.fn(args))


if __name__ == "__main__":
    main()
