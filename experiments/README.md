# Experiments

Measurements for the slides. Standard library only; the plots are written as
SVG by `svgplot.py`. Run everything from the repository root. The public tests
are expected in `../tests/fm`; set `FM_TESTS=/path/to/tests/fm` if they are
elsewhere.

| Script | What it does | Output (in `results/`) |
|---|---|---|
| `report.py` | Report items 1–4 on `part40.txt` (seed 1, 20 starts, as in `run.py part`) | `report.txt`, `item1_one_pass.svg`, `item2_passes.svg`, `item3_starts.svg`, `item4_graph_vs_hyper.svg` |
| `timing.py [SIZES...]` | Report item 5: time of one pass, scan (`fm_pass`) vs gain buckets, on generated netlists (default 250 to 4000 cells) and the growth exponents | `timing.txt`, `item5_timing.svg` |
| `sa.py [FILE...]` | Simulated annealing over single-cell moves; on its own it runs on part12 and part40 | printed |
| `buckets.py` | FM pass with gain buckets (written by Claude, see `AI_USE.md`); on its own it checks that every bucket pass makes exactly the same moves as `fm_pass`, and times both | printed |
| `compare.py [--quick]` | Alternatives study: FM (1 and 10 starts), FM with gain buckets (10 starts) and SA (1 and 10 runs) on part12, part40 and generated netlists of 100–2000 cells, 3 seeds; cut and run time (about 3 minutes) | `compare.txt`, `compare_cut.svg`, `compare_time.svg` |
| `gen_netlist.py N [SEED]` | Random netlist with N cells, about 1.3 N nets of 2–6 pins, with local structure | netlist on standard output |

```
python3 experiments/report.py
python3 experiments/timing.py
python3 experiments/sa.py
python3 experiments/buckets.py
python3 experiments/compare.py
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
   time should grow as about n²; the bucket pass only touches the moved cell's
   nets, so it should grow about linearly.

## Comparing methods

Every method in `compare.py` has the signature `method(nl, rng) -> side`.
To add one (gain buckets, Kernighan–Lin, ...), write it with that signature and
add a line to `METHODS`. Each result is checked for balance before it counts.

Simulated annealing (`sa.py`): pick a random cell; if the move keeps the
balance, compute delta = −gain. Accept if delta ≤ 0, or with probability
e^(−delta/T) otherwise. T starts at 2.0 and is multiplied by 0.95 after
10·n tries, until it drops below 0.05. The best partition seen is kept.

Gain buckets (`buckets.py`): gains lie in −p..+p (p = most nets on one
cell). Each side keeps an array of 2p+1 sets, one per gain, holding its
unlocked cells; the best legal cell is in the highest non-empty set of a side
that may give up a cell. After a move only the cells on the moved cell's nets
are re-scored and moved between sets. Ties go to the lowest cell index, as in
the scan, so the moves are identical and only the time changes.

Generated netlists (`results/gen*.txt`) are rebuilt by the scripts and are not
committed.
