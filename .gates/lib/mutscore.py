#!/usr/bin/env python3
"""Reference mutation-gate implementation: run mutmut, threshold the kill rate.

Usage (composed in .factory/gates.env):
    GATE_MUTATION_CMD='python3 .gates/lib/mutscore.py --min $MUTATION_MIN'

mutmut's own exit codes and output format are not a stable contract, so this
wrapper owns the interpretation in ONE place: run `mutmut run`, then parse
`mutmut results` for surviving mutants and the run output for totals. If
parsing fails the gate FAILS (mutation-tool-error) — a mutation gate that
can't compute its score must never report green.

Targets are configured in the target repo's own tool config
([tool.mutmut] in pyproject.toml / setup.cfg), not here.
"""
import argparse
import re
import subprocess
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min", type=float, required=True,
                    help="minimum kill rate, percent")
    args = ap.parse_args()

    run = subprocess.run(["mutmut", "run"], capture_output=True, text=True)
    out = run.stdout + run.stderr
    sys.stdout.write(out)

    # mutmut 3.x stats line, e.g.:
    #   47/47  🎉 45 🫥 0  ⏰ 0  🤔 0  🙁 2  🔇 0
    # 🎉 killed, 🙁 survived. The line repeats as a progress spinner, so take
    # the LAST occurrence — the first is always "0/N ... 0".
    # Fall back to mutmut 2.x wording if absent.
    killed = survived = None
    kills = re.findall(r"🎉\s*(\d+)", out)
    if kills:
        killed = int(kills[-1])
        survs = re.findall(r"🙁\s*(\d+)", out)
        survived = int(survs[-1]) if survs else 0
    else:
        mk = re.search(r"(\d+)\s+killed", out)
        ms = re.search(r"(\d+)\s+survived", out)
        if mk and ms:
            killed, survived = int(mk.group(1)), int(ms.group(1))

    if killed is None:
        print("mutscore: could not parse mutmut output — failing the gate "
              "(a mutation gate that can't score must not pass)", file=sys.stderr)
        sys.exit(1)

    survived = survived or 0
    total = killed + survived
    if total == 0:
        print("mutscore: zero mutants generated — failing the gate "
              "(nothing was actually tested)", file=sys.stderr)
        sys.exit(1)

    rate = 100.0 * killed / total
    print(f"mutscore: {killed}/{total} mutants killed = {rate:.1f}% "
          f"(floor {args.min}%)")
    if rate < args.min:
        subprocess.run(["mutmut", "results"])  # name the survivors in the log
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
