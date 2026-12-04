import math
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from fm.core_fm import cut_size, gain, side_counts
from fm.netlist import balance_range, parse
from fm.start import random_balanced_start

T_START = 2.0
T_END = 0.05
ALPHA = 0.95
MOVES_PER_T = 10



def sa_partition(nl, rng):
    side = random_balanced_start (nl,rng)
    lo, hi = balance_range(nl.n)
    size = [side.count(0), side.count(1)]
    count = side_counts (nl,side)
    cut = cut_size (nl,side)
    best_side = side[:]
    best_cut = cut
    T = T_START

    while T>T_END:
        for i in range(MOVES_PER_T * nl.n):
            c = rng.randrange(nl.n)
            s = side[c]
            other = 1 - s
            if size[s] - 1 < lo:
                continue
            if size[other] + 1 > hi:
                continue
            delta = -gain(nl, side, count, c)
            if delta <=0 or rng.random() < math.exp(-delta/T):
                s = side[c]
                other = 1 - s
                side[c] = other
                size[s] -= 1
                size[other] += 1
                for e in nl.cell_nets[c]:
                    count[e][s] -= 1
                    count[e][other] += 1
                cut = cut +delta
                if cut < best_cut:
                    best_side = side[:]
                    best_cut = cut
        T = T*ALPHA
    return best_side




def _try(path):
    import random
    nl = parse(path)
    lo, hi = balance_range(nl.n)
    t = time.perf_counter()
    side = sa_partition(nl, random.Random(1))
    secs = time.perf_counter() - t
    ok = len(side) == nl.n and set(side) <= {0, 1} and lo <= side.count(0) <= hi and lo <= side.count(1) <= hi
    print(f"{os.path.basename(path)}: cut {cut_size(nl, side)}, sides {side.count(0)}/{side.count(1)} "
          f"(allowed {lo}..{hi}), {'balanced' if ok else 'NOT BALANCED'}, {secs:.2f} s")


if __name__ == "__main__":
    tests = os.environ.get("FM_TESTS") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tests", "fm")
    paths = sys.argv[1:] or [os.path.join(tests, "visible", f) for f in ("part12.txt", "part40.txt")]
    for p in paths:
        _try(p)
    print("references: part12 cut 2 (bound 3), part40 cut 5 (bound 6)")
