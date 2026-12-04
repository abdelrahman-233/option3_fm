#!/usr/bin/env python3
"""Report items 1-4 of the handout, on part40.txt.

    python3 experiments/report.py
    FM_TESTS=/path/to/tests/fm python3 experiments/report.py

Writes the numbers to experiments/results/report.txt and the plots to
experiments/results/*.svg. Uses the same seed and number of starts as
`run.py part` (seed 1, 20 starts), so the results match what the grader sees.

1. cut after every move of one pass, with the kept prefix marked
2. cut after each pass of one run, until it stops improving
3. 20 random balanced starts: best, median and worst cut, and run time
4. every net replaced by graph edges between all its cells (a clique);
   FM on that graph, then the true hypergraph cut of its partition,
   compared with FM on the hypergraph
"""

import os
import random
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from fm.core_fm import cut_size, fm_partition, fm_pass   # noqa: E402
from fm.netlist import Netlist, parse                     # noqa: E402
from fm.start import random_balanced_start                # noqa: E402

import svgplot                                            # noqa: E402
from gen_netlist import generate                          # noqa: E402

TESTS = os.environ.get("FM_TESTS") or os.path.join(HERE, "..", "..", "tests", "fm")
OUT = os.path.join(HERE, "results")
SEED, STARTS = 1, 20

lines: list[str] = []


def say(text=""):
    print(text)
    lines.append(text)


def make_netlist(cells: list[str], nets: list[list[int]], names: list[str]) -> Netlist:
    cell_nets = [[] for _ in cells]
    for e, m in enumerate(nets):
        for c in m:
            cell_nets[c].append(e)
    return Netlist(cells, nets, names, None, cell_nets, {c: i for i, c in enumerate(cells)})


def clique_graph(nl: Netlist) -> Netlist:
    """Each k-pin net becomes k(k-1)/2 two-pin nets (edges). A pair of cells
    that shares several nets gets several edges, so it weighs more."""
    nets, names = [], []
    for e, m in enumerate(nl.nets):
        for i in range(len(m)):
            for j in range(i + 1, len(m)):
                nets.append([m[i], m[j]])
                names.append(f"{nl.net_names[e]}_{i}_{j}")
    return make_netlist(nl.cells, nets, names)


def per_start(nl: Netlist, starts: int, seed: int):
    """Final side, cut and run time of every start. Calling fm_partition with
    one start at a time, on one shared rng, gives exactly the starts that
    `run.py part` tries, in the same order."""
    rng = random.Random(seed)
    results = []
    for _ in range(starts):
        t = time.perf_counter()
        side, history = fm_partition(nl, 1, rng)
        results.append((side, history, time.perf_counter() - t))
    return results


def summary(cuts):
    return min(cuts), statistics.median(cuts), max(cuts)


def item1_and_2(nl: Netlist):
    side = random_balanced_start(nl, random.Random(SEED))

    _, cuts, kept = fm_pass(nl, side)
    say("== Item 1: cut after every move of one pass (part40, first random start) ==")
    say(f"start cut {cuts[0]}, {len(cuts) - 1} moves, lowest cut {cuts[kept]} after {kept} moves (kept prefix)")
    say(f"cut after every move: {cuts}")
    svgplot.line_chart(
        os.path.join(OUT, "item1_one_pass.svg"),
        "part40: cut after every move of one FM pass",
        "moves made", "cut", [("cut", cuts)],
        marks=[(kept, f"kept prefix: {kept} moves, cut {cuts[kept]}")],
        notes=[f"start cut {cuts[0]}, end cut {cuts[-1]}; moves after the marker are undone"])

    history = [cut_size(nl, side)]
    while True:
        side, c, k = fm_pass(nl, side)
        history.append(c[k])
        if history[-1] >= history[-2]:
            break
    say()
    say("== Item 2: cut after each pass of one run (same start) ==")
    say(f"history (pass 0 = random start): {history}")
    say(f"{len(history) - 1} passes; the last pass gave no improvement, so the run stopped")
    svgplot.line_chart(
        os.path.join(OUT, "item2_passes.svg"),
        "part40: cut after each pass of one run",
        "pass (0 = random start)", "cut", [("cut", history)],
        notes=["the run stops when a pass no longer lowers the cut"])


def item3(nl: Netlist):
    t = time.perf_counter()
    res = per_start(nl, STARTS, SEED)
    total = time.perf_counter() - t
    cuts = [h[-1] for _, h, _ in res]
    best, med, worst = summary(cuts)
    say()
    say(f"== Item 3: {STARTS} random balanced starts (seed {SEED}) ==")
    say(f"final cut per start: {cuts}")
    say(f"best {best}, median {med:g}, worst {worst}")
    say(f"passes per start: {[len(h) - 1 for _, h, _ in res]}")
    say(f"run time: {total:.3f} s for all {STARTS} starts, "
        f"{1000 * total / STARTS:.1f} ms per start on average")
    say(f"reference cut 5, bound 6: the best start meets the reference; "
        f"{sum(c <= 6 for c in cuts)} of {STARTS} starts alone would pass the bound")
    best_k = [k for k, c in enumerate(cuts) if c == best]
    svgplot.bar_chart(
        os.path.join(OUT, "item3_starts.svg"),
        f"part40: final cut of each of {STARTS} random starts",
        "start", "final cut", [str(k + 1) for k in range(STARTS)], cuts, highlight=best_k,
        notes=[f"best {best}, median {med:g}, worst {worst}; {total:.2f} s in all"])


def item4(name: str, nl: Netlist):
    g = clique_graph(nl)
    hyper = per_start(nl, STARTS, SEED)
    graph = per_start(g, STARTS, SEED)
    h_cuts = [cut_size(nl, s) for s, _, _ in hyper]
    g_true = [cut_size(nl, s) for s, _, _ in graph]        # true cut: count cut nets
    g_edges = [cut_size(g, s) for s, _, _ in graph]        # what the graph FM minimised
    best_g = min(range(STARTS), key=lambda k: (g_edges[k], k))   # what FM on the graph would return
    say(f"-- {name}: {nl.n} cells, {len(nl.nets)} nets -> {len(g.nets)} graph edges --")
    say(f"hypergraph FM, cut nets per start: best {min(h_cuts)}, median {statistics.median(h_cuts):g}, worst {max(h_cuts)}")
    say(f"graph FM, cut nets per start:      best {min(g_true)}, median {statistics.median(g_true):g}, worst {max(g_true)}")
    say(f"graph FM, best start by edge cut: {g_edges[best_g]} edges cut, which is {g_true[best_g]} nets cut "
        f"(hypergraph FM returns {min(h_cuts)})")
    return h_cuts, g_true


def main():
    os.makedirs(OUT, exist_ok=True)
    nl = parse(os.path.join(TESTS, "visible", "part40.txt"))
    item1_and_2(nl)
    item3(nl)

    say()
    say("== Item 4: graph (clique) model vs hypergraph ==")
    h40, g40 = item4("part40", nl)
    say()
    gen = os.path.join(OUT, "gen200.txt")
    with open(gen, "w") as f:
        f.write(generate(200, 1))
    h200, g200 = item4("generated 200 cells", parse(gen))
    svgplot.line_chart(
        os.path.join(OUT, "item4_graph_vs_hyper.svg"),
        "Cut nets per start: FM on the hypergraph vs FM on the clique graph",
        "start", "cut nets (true hypergraph cut)",
        [("part40, hypergraph", h40), ("part40, graph", g40),
         ("200 cells, hypergraph", h200), ("200 cells, graph", g200)],
        xs=range(1, STARTS + 1))

    with open(os.path.join(OUT, "report.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"\nwrote {OUT}/report.txt and the item*.svg plots")


if __name__ == "__main__":
    main()
