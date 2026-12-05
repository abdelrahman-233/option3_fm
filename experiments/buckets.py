
import os
import random
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from fm.core_fm import cut_size, fm_pass, gain, side_counts   # noqa: E402
from fm.netlist import balance_range, parse                   # noqa: E402
from fm.start import random_balanced_start                    # noqa: E402


def fm_pass_buckets(nl, side):
    """One FM pass. Same inputs and outputs as fm_pass: (side, cuts, kept)."""
    side = list(side)
    lo, hi = balance_range(nl.n)
    size = [side.count(0), side.count(1)]
    count = side_counts(nl, side)
    cut = cut_size(nl, side)

    p = max(1, max(len(cn) for cn in nl.cell_nets))
    buckets = [[set() for _ in range(2 * p + 1)] for _ in (0, 1)]
    g_of = [0] * nl.n                       # current gain of every unlocked cell
    top = [0, 0]                            # highest bucket index that may be non-empty, per side
    for c in range(nl.n):
        g = gain(nl, side, count, c)
        g_of[c] = g
        buckets[side[c]][g + p].add(c)
        top[side[c]] = max(top[side[c]], g + p)

    locked = [False] * nl.n
    moves = []
    cuts = [cut]

    while True:
        # Best candidate: the top non-empty bucket of each side that may give up a cell.
        best, best_gain = -1, 0
        for s in (0, 1):
            if size[s] - 1 < lo or size[1 - s] + 1 > hi:
                continue
            b = buckets[s]
            k = top[s]
            while k >= 0 and not b[k]:
                k -= 1
            top[s] = max(k, 0)
            if k >= 0:
                c = min(b[k])                   # lowest index on a tie, as in the scan
                if best == -1 or k - p > best_gain or (k - p == best_gain and c < best):
                    best, best_gain = c, k - p
        if best == -1:
            break

        # Apply the move (same as fm_pass), and take the cell out of the buckets.
        s = side[best]
        other = 1 - s
        buckets[s][best_gain + p].discard(best)
        locked[best] = True
        side[best] = other
        size[s] -= 1
        size[other] += 1
        for e in nl.cell_nets[best]:
            count[e][s] -= 1
            count[e][other] += 1
        cut -= best_gain
        moves.append(best)
        cuts.append(cut)

        # Only cells on the moved cell's nets can change gain.
        for e in nl.cell_nets[best]:
            for d in nl.nets[e]:
                if locked[d]:
                    continue
                g = gain(nl, side, count, d)
                if g != g_of[d]:
                    sd = side[d]
                    buckets[sd][g_of[d] + p].discard(d)
                    buckets[sd][g + p].add(d)
                    g_of[d] = g
                    top[sd] = max(top[sd], g + p)

    kept = 0
    for k in range(len(cuts)):
        if cuts[k] < cuts[kept]:
            kept = k
    for i in range(kept, len(moves)):
        c = moves[i]
        side[c] = 1 - side[c]
    return side, cuts, kept


def fm_partition_buckets(nl, starts, rng):
    """Same as fm.core_fm.fm_partition, with the bucket pass."""
    best_side, best_history = None, None
    for _ in range(starts):
        side = random_balanced_start(nl, rng)
        history = [cut_size(nl, side)]
        while True:
            side, cuts, kept = fm_pass_buckets(nl, side)
            history.append(cuts[kept])
            if history[-1] >= history[-2]:
                break
        if best_side is None or history[-1] < best_history[-1]:
            best_side, best_history = side, history
    return best_side, best_history


# ---------------------------------------------------------------------------
# Self-check: correctness against the scan, and speed.
# ---------------------------------------------------------------------------
def _check():
    from gen_netlist import generate
    here = os.path.dirname(os.path.abspath(__file__))
    tests = os.environ.get("FM_TESTS") or os.path.join(here, "..", "..", "tests", "fm")
    nls = [("part12", parse(os.path.join(tests, "visible", "part12.txt"))),
           ("part40", parse(os.path.join(tests, "visible", "part40.txt")))]
    out = os.path.join(here, "results")
    os.makedirs(out, exist_ok=True)
    for n in (500, 2000):
        path = os.path.join(out, f"gen{n}.txt")
        with open(path, "w") as f:
            f.write(generate(n, 1))
        nls.append((f"gen{n}", parse(path)))

    for name, nl in nls:
        lo, hi = balance_range(nl.n)
        scan_cuts, buck_cuts, t_scan, t_buck = [], [], 0.0, 0.0
        for seed in range(5):
            start = random_balanced_start(nl, random.Random(seed))
            t = time.perf_counter(); s1, c1, k1 = fm_pass(nl, start); t_scan += time.perf_counter() - t
            t = time.perf_counter(); s2, c2, k2 = fm_pass_buckets(nl, start); t_buck += time.perf_counter() - t
            # The bucket pass must be self-consistent: its recorded cut is the real cut,
            # and its result is balanced.
            assert c2[k2] == cut_size(nl, s2), "recorded cut != real cut"
            assert c2[0] == c1[0]
            assert lo <= s2.count(0) <= hi and lo <= s2.count(1) <= hi, "unbalanced"
            assert (s1, c1, k1) == (s2, c2, k2), "bucket pass differs from the scan"
            scan_cuts.append(c1[k1])
            buck_cuts.append(c2[k2])
        print(f"{name:>8}: one pass from 5 starts | scan cuts {scan_cuts} {t_scan / 5:.3f}s/pass "
              f"| buckets cuts {buck_cuts} {t_buck / 5:.3f}s/pass | speed-up {t_scan / max(t_buck, 1e-9):.1f}x")


if __name__ == "__main__":
    _check()
