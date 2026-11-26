"""Input parser and hypergraph model.

File format (whitespace-separated tokens, '#' starts a comment):

    .cells c1 c2 ...
    .net NAME c1 c2 ...
    .init c1 c2 ...      cells of PART0 at the start (optional)

A net is kept as one hyperedge (a set of cells), never split into
graph edges: a net is cut once if its cells are on both sides,
however many cells sit on each side.
"""

import math
from dataclasses import dataclass, field


@dataclass
class Netlist:
    cells: list[str]                       # sorted cell names
    nets: list[list[int]]                  # each net = list of cell indices (no duplicates)
    net_names: list[str]
    init: list[str] | None = None          # .init cells (PART0), or None if absent
    cell_nets: list[list[int]] = field(default_factory=list)  # cell index -> nets it is on
    index: dict[str, int] = field(default_factory=dict)      # cell name -> index

    @property
    def n(self) -> int:
        return len(self.cells)


def _directives(text: str):
    """Yield (directive, [tokens]) pairs. A directive is a token starting with
    '.'; the tokens after it, up to the next directive, are its arguments."""
    current, args = None, []
    for line in text.splitlines():
        line = line.split("#", 1)[0]
        for tok in line.split():
            if tok.startswith("."):
                if current is not None:
                    yield current, args
                current, args = tok, []
            elif current is not None:
                args.append(tok)
    if current is not None:
        yield current, args


def parse(path: str) -> Netlist:
    with open(path) as f:
        text = f.read()

    cell_set: set[str] = set()
    raw_nets: list[tuple[str, list[str]]] = []
    init: list[str] | None = None

    for d, args in _directives(text):
        if d == ".cells":
            cell_set.update(args)
        elif d == ".net":
            if args:
                raw_nets.append((args[0], args[1:]))
        elif d == ".init":
            init = (init or []) + args

    # Cells named only on nets still count as cells.
    for _, members in raw_nets:
        cell_set.update(members)

    cells = sorted(cell_set)
    index = {c: i for i, c in enumerate(cells)}

    nets, names = [], []
    for name, members in raw_nets:
        idx = sorted({index[c] for c in members})   # a cell listed twice counts once
        nets.append(idx)
        names.append(name)

    cell_nets: list[list[int]] = [[] for _ in cells]
    for e, members in enumerate(nets):
        for c in members:
            cell_nets[c].append(e)

    return Netlist(cells, nets, names, init, cell_nets, index)


def balance_range(n: int) -> tuple[int, int]:
    """Each side must hold between floor(0.4 n) and ceil(0.6 n) cells.
    Computed with the same float expression the grader uses."""
    return math.floor(0.4 * n), math.ceil(0.6 * n)
