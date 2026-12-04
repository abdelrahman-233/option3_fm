#!/usr/bin/env python3
"""Generate a random netlist in the project's input format.

    python3 experiments/gen_netlist.py N [SEED] > netlist.txt

N cells named c0000, c0001, ...; about 1.3 N nets of 2 to 6 pins. Each net
picks its cells near a random "home" cell (within +-10 positions, wrapping
around), so the netlist has local structure like a real circuit and a good
cut exists, instead of being pure noise. A second pass adds one net per
isolated cell so every cell is on at least one net.
"""

import random
import sys

PIN_CHOICES = [2, 2, 2, 3, 3, 4, 5, 6]    # mostly small nets, some up to 6 pins
NETS_PER_CELL = 1.3
WINDOW = 10


def generate(n: int, seed: int = 1) -> str:
    rng = random.Random(seed)
    width = len(str(n - 1))
    cells = [f"c{i:0{width}d}" for i in range(n)]
    nets: list[list[int]] = []
    used = [False] * n

    for _ in range(int(NETS_PER_CELL * n)):
        k = rng.choice(PIN_CHOICES)
        home = rng.randrange(n)
        members = {home}
        while len(members) < k:
            members.add((home + rng.randint(-WINDOW, WINDOW)) % n)
        nets.append(sorted(members))
        for c in members:
            used[c] = True

    for c in range(n):                      # no isolated cells
        if not used[c]:
            nets.append(sorted({c, (c + 1) % n}))

    lines = [f"# random netlist: {n} cells, {len(nets)} nets, seed {seed}",
             ".cells " + " ".join(cells)]
    for e, members in enumerate(nets):
        lines.append(f".net n{e} " + " ".join(cells[c] for c in members))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__.strip(), file=sys.stderr)
        sys.exit(2)
    n = int(sys.argv[1])
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    sys.stdout.write(generate(n, seed))
