# Experiments

Measurements for the slides. Standard library only; the plots are written as
SVG by `svgplot.py`. Run everything from the repository root. The public tests
are expected in `../tests/fm`; set `FM_TESTS=/path/to/tests/fm` if they are
elsewhere.

| Script | What it does | Output (in `results/`) |
|---|---|---|
| `report.py` | Report items 1–4 on `part40.txt` (seed 1, 20 starts, as in `run.py part`) | `report.txt`, `item1_one_pass.svg`, `item2_passes.svg`, `item3_starts.svg`, `item4_graph_vs_hyper.svg` |
| `timing.py [SIZES...]` | Report item 5: time of one `fm_pass` on generated netlists (default 250, 500, 1000, 2000 cells) and the growth exponent | `timing.txt`, `item5_timing.svg` |
| `gen_netlist.py N [SEED]` | Random netlist with N cells, about 1.3 N nets of 2–6 pins, with local structure | netlist on standard output |

```
python3 experiments/report.py
python3 experiments/timing.py
python3 experiments/gen_netlist.py 1000 > big.txt
```

## What each report item measures

1. **One pass:** the cut after every move of the first pass from one random
   start, with the kept prefix (lowest cut) marked.
2. **One run:** the cut after each pass from that same start, until a pass no
   longer lowers the cut.
3. **Random starts:** the final cut of each of 20 starts; best, median, worst,
   and the run time.
4. **Graph vs hypergraph:** every k-pin net is replaced by k(k−1)/2 edges (a
   clique). FM runs on that graph, and its partition is then scored by the true
   hypergraph cut (cut nets). Compared with FM on the hypergraph, on `part40`
   and on a generated 200-cell netlist.
5. **Timing:** one pass from a random start, best of 3 runs, at each size.
   `fm_pass` scans every unlocked cell for the best gain at every move, so the
   time should grow as about n².

Generated netlists (`results/gen*.txt`) are rebuilt by the scripts and are not
committed.
