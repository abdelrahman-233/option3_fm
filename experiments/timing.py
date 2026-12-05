#!/usr/bin/env python3
"""Report item 5: time one FM pass on generated netlists of growing size.

    python3 experiments/timing.py                 # sizes 250 500 1000 2000
    python3 experiments/timing.py 500 1000 4000   # your own sizes

For each size, generates a netlist (experiments/gen_netlist.py), times one
fm_pass from a random balanced start (best of REPEATS runs), and estimates
how the time grows: if time ~ n^k, then k = log(t2/t1) / log(n2/n1).

fm_pass finds the highest-gain cell by scanning every unlocked cell and
recomputing its gain, for each of the n moves, so we expect about n^2
growth. Gain buckets would make finding the best cell O(1), and one pass
about linear in the number of pins.

Writes experiments/results/timing.txt and item5_timing.svg.
"""

import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from fm.core_fm import fm_pass            # noqa: E402
from fm.netlist import parse              # noqa: E402
from fm.start import random_balanced_start  # noqa: E402

from buckets import fm_pass_buckets       # noqa: E402

import svgplot                            # noqa: E402
from gen_netlist import generate          # noqa: E402

OUT = os.path.join(HERE, "results")
REPEATS = 3


def time_pass(n: int):
    path = os.path.join(OUT, f"gen{n}.txt")
    with open(path, "w") as f:
        f.write(generate(n, 1))
    nl = parse(path)
    pins = sum(len(m) for m in nl.nets)
    best, best_b = math.inf, math.inf
    for r in range(REPEATS):
        side = random_balanced_start(nl, random.Random(r))
        t = time.perf_counter()
        fm_pass(nl, side)
        best = min(best, time.perf_counter() - t)
        t = time.perf_counter()
        fm_pass_buckets(nl, side)
        best_b = min(best_b, time.perf_counter() - t)
    return nl, pins, best, best_b


def main():
    sizes = [int(a) for a in sys.argv[1:]] or [250, 500, 1000, 2000, 4000]
    os.makedirs(OUT, exist_ok=True)
    lines = [f"one fm_pass, best of {REPEATS} runs, generated netlists (seed 1)",
             f"{'cells':>7} {'nets':>7} {'pins':>7} {'scan s':>9} {'growth k':>9} {'bucket s':>9} {'growth k':>9}"]
    print(lines[0]); print(lines[1])
    times, btimes = [], []
    for n in sizes:
        nl, pins, t, tb = time_pass(n)
        k = kb = ""
        if times:
            n0, t0 = times[-1]
            k = f"{math.log(t / t0) / math.log(n / n0):.2f}"
            kb = f"{math.log(tb / btimes[-1][1]) / math.log(n / n0):.2f}"
        times.append((n, t))
        btimes.append((n, tb))
        row = f"{n:>7} {len(nl.nets):>7} {pins:>7} {t:>9.3f} {k:>9} {tb:>9.4f} {kb:>9}"
        print(row)
        lines.append(row)

    n0, t0 = times[0]
    overall = math.log(times[-1][1] / t0) / math.log(times[-1][0] / n0)
    overall_b = math.log(btimes[-1][1] / btimes[0][1]) / math.log(times[-1][0] / n0)
    note = f"overall growth: scan ~ n^{overall:.2f} (n^2 expected), buckets ~ n^{overall_b:.2f} (about n expected)"
    print(note)
    lines.append(note)

    ref = [t0 * (n / n0) ** 2 for n, _ in times]      # pure n^2 from the first point
    svgplot.line_chart(
        os.path.join(OUT, "item5_timing.svg"),
        "Time of one FM pass vs netlist size: scan vs gain buckets",
        "cells", "seconds",
        [("n^2 from the first point", ref), ("scan (fm_pass)", [t for _, t in times]),
         ("gain buckets", [t for _, t in btimes])],
        xs=[n for n, _ in times], notes=[note])

    with open(os.path.join(OUT, "timing.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"wrote {OUT}/timing.txt and item5_timing.svg")


if __name__ == "__main__":
    main()
