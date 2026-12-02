# Hypergraph partitioner (Fiduccia–Mattheyses)

CSCE 3304 Digital Design II, Project 2, Option 3.

Python 3.10+, standard library only.

```
python3 run.py pass FILE              # one FM pass from the .init partition
python3 run.py part FILE              # full partitioner (ignores .init)
python3 run.py draw FILE PARTITION    # SVG of a partition
```

Layout:

- `run.py`         command-line entry point
- `fm/netlist.py`  input parser and hypergraph model
- `fm/start.py`    random balanced starting partitions for `part`
- `fm/draw.py`     SVG picture of a partition for `draw`
- `fm/core_fm.py`  cut, gains and one FM pass
- `check.py`       step-by-step checks for `fm/core_fm.py`

Checking:

```
python3 check.py                                            # checks in build order (add `part` for part checks only)
cd .. && python3 grade.py fm --sub fm-partitioner --only core
```
