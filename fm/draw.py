"""SVG picture of a partition: `python3 run.py draw FILE PARTITION`.

PARTITION is a file in the output format of `pass` / `part`:

    CUT k
    PART0 a b ...
    PART1 c d ...

The picture shows the two sides as separate regions, every cell as a
labelled circle, and every net as a star (lines from a centre dot to its
cells). Cut nets are drawn in red on top; the title gives the cut and the
side sizes. Inside each side, cells on many cut nets are placed nearest the
boundary, so the red stars stay short and readable.
"""

import math
from xml.sax.saxutils import escape

from fm.netlist import Netlist

CELL_R = 16        # cell circle radius
STEP = 64          # distance between cell centres
PAD = 40           # padding inside a side region
GAP = 120          # space between the two regions
TOP = 120          # room for the title and side labels above the regions
MIN_W = 960        # wide enough for the title on small netlists
LEGEND_H = 70      # room for the legend below the regions

SIDE_FILL = ("#EEEDFE", "#E1F5EE")     # side 0 purple, side 1 teal
SIDE_STROKE = ("#534AB7", "#0F6E56")
CUT_COLOR = "#E24B4A"
NET_COLOR = "#888780"


def read_partition(path: str, nl: Netlist) -> list[int]:
    """side[c] for every cell, from a CUT / PART0 / PART1 file.
    Cells missing from both lines go on side 1."""
    side = [1] * nl.n
    with open(path) as f:
        for line in f:
            tok = line.split()
            if tok and tok[0] == "PART0":
                for name in tok[1:]:
                    if name in nl.index:
                        side[nl.index[name]] = 0
    return side


def _layout(nl: Netlist, side: list[int], cut_nets: set[int]):
    """Centre (x, y) of every cell, plus the two region rectangles."""
    on_cut = [0] * nl.n
    for e in cut_nets:
        for c in nl.nets[e]:
            on_cut[c] += 1

    members = [[c for c in range(nl.n) if side[c] == s] for s in (0, 1)]
    biggest = max(1, len(members[0]), len(members[1]))
    rows = max(1, math.ceil(math.sqrt(biggest)))      # same height for both sides
    cols = [max(1, math.ceil(len(m) / rows)) for m in members]

    width = [PAD * 2 + (k - 1) * STEP for k in cols]
    height = PAD * 2 + (rows - 1) * STEP
    x0 = [PAD, PAD + width[0] + GAP]
    pos = [(0.0, 0.0)] * nl.n

    for s in (0, 1):
        # Most-cut cells first, so they land in the columns next to the boundary.
        order = sorted(members[s], key=lambda c: (-on_cut[c], nl.cells[c]))
        for k, c in enumerate(order):
            col, row = divmod(k, rows)
            if s == 0:
                col = cols[0] - 1 - col          # side 0 fills from its right edge
            pos[c] = (x0[s] + PAD + col * STEP, TOP + PAD + row * STEP)

    regions = [(x0[s], TOP, width[s], height) for s in (0, 1)]
    return pos, regions


def render(nl: Netlist, side: list[int]) -> str:
    cut_nets = {e for e, m in enumerate(nl.nets) if len({side[c] for c in m}) > 1}
    size = [side.count(0), side.count(1)]
    pos, regions = _layout(nl, side, cut_nets)

    total_w = max(MIN_W, regions[1][0] + regions[1][2] + PAD)
    total_h = TOP + regions[0][3] + LEGEND_H
    title = f"FM partition: cut {len(cut_nets)}, PART0 {size[0]} cells, PART1 {size[1]} cells"

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_w} {total_h}" '
        f'width="{total_w}" height="{total_h}" font-family="sans-serif">',
        f"<title>{escape(title)}</title>",
        f'<rect x="0" y="0" width="{total_w}" height="{total_h}" fill="white"/>',
        f'<text x="{PAD}" y="40" font-size="22" font-weight="bold">{escape(title)}</text>',
        f'<text x="{PAD}" y="66" font-size="14" fill="#5F5E5A">'
        f'{len(nl.nets)} nets, {len(cut_nets)} cut (red). Each net is a star from a centre dot to its cells.</text>',
    ]

    # Regions
    for s, (x, y, w, h) in enumerate(regions):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" '
                   f'fill="{SIDE_FILL[s]}" stroke="{SIDE_STROKE[s]}" stroke-width="2"/>')
        out.append(f'<text x="{x + 12}" y="{y - 10}" font-size="16" font-weight="bold" '
                   f'fill="{SIDE_STROKE[s]}">PART{s} ({size[s]} cells)</text>')

    # Nets: uncut first, cut ones on top
    for want_cut in (False, True):
        for e, m in enumerate(nl.nets):
            if (e in cut_nets) != want_cut or not m:
                continue
            cx = sum(pos[c][0] for c in m) / len(m)
            cy = sum(pos[c][1] for c in m) / len(m)
            color = CUT_COLOR if want_cut else NET_COLOR
            sw, op = (2.5, 0.9) if want_cut else (1.2, 0.55)
            out.append(f'<g stroke="{color}" stroke-width="{sw}" opacity="{op}">')
            for c in m:
                out.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{pos[c][0]:.1f}" y2="{pos[c][1]:.1f}"/>')
            out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.5" fill="{color}"/>')
            out.append("</g>")

    # Cells on top of the nets
    for c in range(nl.n):
        x, y = pos[c]
        s = side[c]
        out.append(f'<circle cx="{x}" cy="{y}" r="{CELL_R}" fill="white" '
                   f'stroke="{SIDE_STROKE[s]}" stroke-width="2"/>')
        out.append(f'<text x="{x}" y="{y + 4}" font-size="11" text-anchor="middle">'
                   f"{escape(nl.cells[c])}</text>")

    # Legend
    ly = TOP + regions[0][3] + 35
    items = [
        ("line", CUT_COLOR, "cut net"),
        ("line", NET_COLOR, "uncut net"),
        ("box", 0, "PART0"),
        ("box", 1, "PART1"),
    ]
    x = PAD
    for kind, val, label in items:
        if kind == "line":
            out.append(f'<line x1="{x}" y1="{ly}" x2="{x + 30}" y2="{ly}" stroke="{val}" stroke-width="3"/>')
        else:
            out.append(f'<rect x="{x}" y="{ly - 9}" width="30" height="18" rx="4" '
                       f'fill="{SIDE_FILL[val]}" stroke="{SIDE_STROKE[val]}" stroke-width="2"/>')
        out.append(f'<text x="{x + 38}" y="{ly + 5}" font-size="14">{label}</text>')
        x += 140

    out.append("</svg>")
    return "\n".join(out)
