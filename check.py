#!/usr/bin/env python3
"""Step-by-step checks for fm/core_fm.py.

    python3 check.py
    FM_TESTS=/path/to/tests/fm python3 check.py   (if the tests are elsewhere)

Runs the checks in build order (cut, gains, pass) and stops at the
first one that fails, showing what was expected and what you got.
"""

import os
import sys

from fm import core_fm as mine
from fm.netlist import parse

# The handout's tests/fm folder. Default: next to this repo's folder;
# set FM_TESTS=/path/to/tests/fm if the repo lives somewhere else.
TESTS = os.environ.get("FM_TESTS") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "tests", "fm")


def start(name):
    nl = parse(os.path.join(TESTS, "visible", name + ".txt"))
    init = set(nl.init)
    return nl, [0 if c in init else 1 for c in nl.cells]


def check(label, got, want):
    if got == want:
        print(f"PASS  {label}")
        return
    print(f"FAIL  {label}\n      expected: {want}\n      got:      {got}")
    sys.exit(1)


def run(label, fn):
    try:
        return fn()
    except NotImplementedError:
        print(f"TODO  {label}: not written yet")
        sys.exit(1)


def main():
    nl1, s1 = start("pass1")
    nl2, s2 = start("pass2")

    # Step 3: cut
    check("cut of pass1 from .init", run("cut_size", lambda: mine.cut_size(nl1, s1)), 7)
    check("cut of pass2 from .init", run("cut_size", lambda: mine.cut_size(nl2, s2)), 9)

    # Step 4: gains
    count = run("side_counts", lambda: mine.side_counts(nl1, s1))
    gains = run("gain", lambda: {nl1.cells[c]: mine.gain(nl1, s1, count, c) for c in range(nl1.n)})
    check("gains on pass1 from .init", gains,
          {"a": 0, "b": 2, "c": 2, "d": 1, "e": 2, "f": 1, "g": 1, "h": 2})

    # Step 5: one pass
    before = s1[:]
    new, cuts, kept = run("fm_pass", lambda: mine.fm_pass(nl1, s1))
    check("fm_pass leaves the input list unchanged", s1, before)
    check("cut after every move on pass1", cuts, [7, 5, 4, 3, 3, 3, 3, 5, 7])
    check("kept prefix on pass1", kept, 3)

    # Final partitions against the expected outputs
    for name in ("pass1", "pass2"):
        nl, s = start(name)
        new, _, _ = mine.fm_pass(nl, s)
        p0 = [c for i, c in enumerate(nl.cells) if new[i] == 0]
        p1 = [c for i, c in enumerate(nl.cells) if new[i] == 1]
        got = f"CUT {mine.cut_size(nl, new)}\nPART0 {' '.join(p0)}\nPART1 {' '.join(p1)}"
        want = open(os.path.join(TESTS, "expected", name + ".out")).read().strip()
        check(f"{name} output matches expected", got, want)

    print("\nAll checks pass. Now run the real grader:")
    print("  cd .. && python3 grade.py fm --sub fm-partitioner --only core")


if __name__ == "__main__":
    main()
