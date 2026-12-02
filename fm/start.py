"""Random balanced starting partitions for the full partitioner."""

import random

from fm.netlist import Netlist


def random_balanced_start(nl: Netlist, rng: random.Random) -> list[int]:
    """Return side[c] (0 or 1) for every cell: a random half of the cells
    on side 0 and the rest on side 1.

    n // 2 cells on side 0 is always inside the balance range
    [floor(0.4 n), ceil(0.6 n)]. Pass the same rng (random.Random(seed))
    to get the same starts again, so runs can be repeated.
    """
    order = list(range(nl.n))
    rng.shuffle(order)
    side = [1] * nl.n
    for c in order[: nl.n // 2]:
        side[c] = 0
    return side
