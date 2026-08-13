#!/usr/bin/env python3
"""Protected-path matcher for gate 00.

Reads changed file paths on stdin (one per line) and pattern files as
arguments; prints every changed path that matches a pattern, exits 1 if any
matched, 0 if none. Deliberately NOT full gitignore semantics — three simple,
documented forms (SCHEMA.md), so the match result is predictable by reading
the list:

  dir/**       everything under dir/ (prefix match)
  fnmatch glob anything containing * ? [ — matched with fnmatch against the
               full repo-relative path
  exact path   everything else

Lines starting with # and blank lines are comments.
"""
import fnmatch
import sys


def load_patterns(files):
    patterns = []
    for pf in files:
        try:
            text = open(pf).read()
        except FileNotFoundError:
            continue
        for line in text.splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                patterns.append(line)
    return patterns


def matches(path, pattern):
    if pattern.endswith("/**"):
        return path.startswith(pattern[:-2])  # keep trailing '/'
    if any(c in pattern for c in "*?["):
        return fnmatch.fnmatch(path, pattern)
    return path == pattern


def main():
    patterns = load_patterns(sys.argv[1:])
    hit = False
    for raw in sys.stdin:
        path = raw.strip()
        if not path:
            continue
        for pat in patterns:
            if matches(path, pat):
                print(f"{path}\t{pat}")
                hit = True
                break
    sys.exit(1 if hit else 0)


if __name__ == "__main__":
    main()
