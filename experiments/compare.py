#!/usr/bin/env python3
"""Compare partitioning methods on the same inputs: cut and run time vs size.

    python3 experiments/compare.py
    python3 experiments/compare.py --quick        # smaller sizes, one seed

Every method is a function  method(nl, rng) -> side  (a 0/1 list per cell).
Each one runs on the public files and on generated netlists of growing size,
once per seed; the table gives the mean cut, the best cut and the mean time.
Every result is checked for balance before it counts.

To add a method (gain buckets, Kernighan-Lin, ...): write it with the same
signature and add a line to METHODS below.

Writes experiments/results/compare.txt, compare_cut.svg and compare_time.svg.
"""

import os
import random
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from fm.core_fm import cut_size, fm_partition    # noqa: E402
from fm.netlist import balance_range, parse      # noqa: E402

import svgplot                                   # noqa: E402
from gen_netlist import generate                 # noqa: E402
from sa import sa_partition                      # noqa: E402
from buckets import fm_partition_buckets          # noqa: E402

TESTS = os.environ.get("FM_TESTS") or os.path.join(HERE, "..", "..", "tests", "fm")
OUT = os.path.join(HERE, "results")


def fm_1(nl, rng):
    return fm_partition(nl, 1, rng)[0]


def fm_10(nl, rng):
    return fm_partition(nl, 10, rng)[0]


def fmb_10(nl, rng):
    return fm_partition_buckets(nl, 10, rng)[0]


def sa_1(nl, rng):
    return sa_partition(nl, rng)


def sa_10(nl, rng):
    best = None
    for _ in range(10):
        side = sa_partition(nl, rng)
        if best is None or cut_size(nl, side) < cut_size(nl, best):
            best = side
    return best


# (name, function, largest netlist it is run on; None = all)
METHODS = [
    ("FM, 1 start", fm_1, None),
    ("FM, 10 starts", fm_10, 1000),       # ~10x the 1-start time; too slow above 1000
    ("FM+buckets, 10 starts", fmb_10, None),   # same moves as FM, 10 starts; faster
    ("SA, 1 run", sa_1, None),
    ("SA, 10 runs", sa_10, None),
]


def balanced(nl, side):
    lo, hi = balance_range(nl.n)
    z = side.count(0)
    return len(side) == nl.n and set(side) <= {0, 1} and lo <= z <= hi and lo <= nl.n - z <= hi


def run_one(fn, nl, seed):
    t = time.perf_counter()
    side = fn(nl, random.Random(seed))
    secs = time.perf_counter() - t
    if not balanced(nl, side):
        raise RuntimeError("unbalanced result")
    return cut_size(nl, side), secs


def main():
    quick = "--quick" in sys.argv
    sizes = [100, 250, 500] if quick else [100, 250, 500, 1000, 2000]
    seeds = [1] if quick else [1, 2, 3]
    os.makedirs(OUT, exist_ok=True)

    inputs = [("part12", parse(os.path.join(TESTS, "visible", "part12.txt"))),
              ("part40", parse(os.path.join(TESTS, "visible", "part40.txt")))]
    for n in sizes:
        path = os.path.join(OUT, f"gen{n}.txt")
        with open(path, "w") as f:
            f.write(generate(n, 1))
        inputs.append((f"gen{n}", parse(path)))

    lines = [f"seeds {seeds}; cut = mean over seeds (best in brackets); time = mean seconds per run",
             "references: part12 cut 2, part40 cut 5", ""]
    header = f"| {'netlist':<8} | {'cells':>5} |" + "".join(f" {name:^21} |" for name, _, _ in METHODS)
    lines += [header, "|" + "---|" * (2 + len(METHODS))]
    print("\n".join(lines))

    table = {name: {} for name, _, _ in METHODS}       # name -> {netlist: (mean cut, mean time)}
    for label, nl in inputs:
        row = f"| {label:<8} | {nl.n:>5} |"
        for name, fn, limit in METHODS:
            if limit is not None and nl.n > limit:
                row += f" {'-':^21} |"
                continue
            runs = [run_one(fn, nl, s) for s in seeds]
            cuts = [c for c, _ in runs]
            secs = statistics.mean(t for _, t in runs)
            table[name][label] = (statistics.mean(cuts), secs)
            row += f" {statistics.mean(cuts):>6.1f} ({min(cuts):>3}) {secs:>7.2f}s |"
        print(row, flush=True)
        lines.append(row)

    gen_labels = [f"gen{n}" for n in sizes]

    def series(i):
        out = []
        for name, _, _ in METHODS:
            ys = [table[name][g][i] for g in gen_labels if g in table[name]]
            if ys:                       # a method skipped on big netlists gives a shorter line
                out.append((name, ys))
        return out

    svgplot.line_chart(os.path.join(OUT, "compare_cut.svg"),
                       "Cut vs netlist size (generated netlists, mean over seeds)",
                       "cells", "cut", series(0), xs=sizes)
    svgplot.line_chart(os.path.join(OUT, "compare_time.svg"),
                       "Run time vs netlist size (generated netlists, mean over seeds)",
                       "cells", "seconds per run", series(1), xs=sizes,
                       notes=["FM, 10 starts is only run up to 1000 cells"])

    with open(os.path.join(OUT, "compare.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"\nwrote {OUT}/compare.txt, compare_cut.svg, compare_time.svg")


if __name__ == "__main__":
    main()
