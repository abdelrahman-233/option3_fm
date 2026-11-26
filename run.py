#!/usr/bin/env python3
"""Fiduccia-Mattheyses hypergraph bipartitioner.

    python3 run.py pass FILE              one FM pass from the .init partition
    python3 run.py part FILE              full partitioner (ignores .init)
    python3 run.py draw FILE PARTITION    SVG of a partition
"""

import sys

from fm.core_fm import cut_size, fm_pass
from fm.netlist import parse


def format_partition(nl, side) -> str:
    p0 = [c for i, c in enumerate(nl.cells) if side[i] == 0]   # nl.cells is sorted
    p1 = [c for i, c in enumerate(nl.cells) if side[i] == 1]
    return "\n".join([
        f"CUT {cut_size(nl, side)}",
        " ".join(["PART0"] + p0),
        " ".join(["PART1"] + p1),
    ])


def cmd_pass(path: str) -> None:
    nl = parse(path)
    init = set(nl.init or [])
    side = [0 if c in init else 1 for c in nl.cells]
    side, _, _ = fm_pass(nl, side)
    print(format_partition(nl, side))


def main(argv: list[str]) -> int:
    if len(argv) >= 2 and argv[0] == "pass":
        cmd_pass(argv[1])
        return 0
    print(__doc__.strip(), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
