#!/usr/bin/env python3
"""Fiduccia-Mattheyses hypergraph bipartitioner.

    python3 run.py pass FILE              one FM pass from the .init partition
    python3 run.py part FILE              full partitioner (ignores .init)
    python3 run.py draw FILE PARTITION    SVG of a partition
"""

import os
import random
import sys

from fm.core_fm import cut_size, fm_pass
from fm.netlist import parse

# Number of random starts for `part`, and the seed that makes runs repeatable.
# FM_STARTS / FM_SEED override them (for experiments; the grader uses the defaults).
STARTS = int(os.environ.get("FM_STARTS", "20"))
SEED = int(os.environ.get("FM_SEED", "1"))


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


def cmd_part(path: str) -> int:
    try:
        from fm.core_fm import fm_partition
    except ImportError:
        print("fm_partition is not written yet in fm/core_fm.py", file=sys.stderr)
        return 1
    nl = parse(path)                      # .init is ignored here
    side, _ = fm_partition(nl, STARTS, random.Random(SEED))
    print(format_partition(nl, side))
    return 0


def cmd_draw(path: str, partition_path: str) -> None:
    from fm.draw import read_partition, render
    nl = parse(path)
    print(render(nl, read_partition(partition_path, nl)))


def main(argv: list[str]) -> int:
    if len(argv) >= 2 and argv[0] == "pass":
        cmd_pass(argv[1])
        return 0
    if len(argv) >= 2 and argv[0] == "part":
        return cmd_part(argv[1])
    if len(argv) >= 3 and argv[0] == "draw":
        cmd_draw(argv[1], argv[2])
        return 0
    print(__doc__.strip(), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
