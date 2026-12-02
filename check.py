#!/usr/bin/env python3
"""Step-by-step checks for fm/core_fm.py.

    python3 check.py          pass checks, then part checks
    python3 check.py part     part checks only
    FM_TESTS=/path/to/tests/fm python3 check.py   (if the tests are elsewhere)

Runs the checks in build order (cut, gains, pass, part) and stops at the
first one that fails, showing what was expected and what you got.
"""

import json
import os
import random
import sys
import time

from fm import core_fm as mine
from fm.netlist import balance_range, parse
from fm.start import random_balanced_start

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


def check_pass():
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


def balanced(nl, side):
    lo, hi = balance_range(nl.n)
    zeros = side.count(0)
    return len(side) == nl.n and set(side) <= {0, 1} and lo <= zeros <= hi and lo <= nl.n - zeros <= hi


def check_part():
    # The random start (support code) must be balanced and repeatable.
    nl = parse(os.path.join(TESTS, "visible", "part40.txt"))
    a = random_balanced_start(nl, random.Random(7))
    b = random_balanced_start(nl, random.Random(7))
    check("random start is balanced", balanced(nl, a), True)
    check("same seed gives the same start", a, b)

    if not hasattr(mine, "fm_partition"):
        print("TODO  fm_partition: not written yet in fm/core_fm.py")
        print("      def fm_partition(nl, starts, rng) -> (side, history)")
        sys.exit(1)

    for name in ("part12", "part40"):
        nl = parse(os.path.join(TESTS, "visible", name + ".txt"))
        ref = json.load(open(os.path.join(TESTS, "expected", name + ".json")))["ref_cut"]
        bound = ref + max(1, ref * 15 // 100)

        t = time.perf_counter()
        side, history = run("fm_partition", lambda: mine.fm_partition(nl, 20, random.Random(1)))
        secs = time.perf_counter() - t

        check(f"{name}: side has one 0/1 entry per cell",
              len(side) == nl.n and set(side) <= {0, 1}, True)
        check(f"{name}: partition is balanced {balance_range(nl.n)}", balanced(nl, side), True)
        cut = mine.cut_size(nl, side)
        check(f"{name}: history is a non-empty list of cuts", isinstance(history, list) and len(history) > 0, True)
        check(f"{name}: history never goes up", all(x >= y for x, y in zip(history, history[1:])), True)
        check(f"{name}: last history entry is the returned cut", history[-1], cut)
        check(f"{name}: cut {cut} within bound {bound} (ref {ref})", cut <= bound, True)
        print(f"      {name}: cut {cut}, history {history}, {secs:.2f} s")


def main():
    only_part = sys.argv[1:] == ["part"]
    if not only_part:
        check_pass()
    check_part()
    print("\nAll checks pass. Now run the real grader:")
    print("  cd .. && python3 grade.py fm --sub fm-partitioner")


if __name__ == "__main__":
    main()
