# algo-race

Race sorting algorithms side by side in your terminal and see which one wins. Standard library only, repeatable with a seed, and every race ends with a ranking table you can paste into a README or a lecture slide.

Each algorithm is a generator that yields once per basic operation (a comparison, or a swap/write). The race advances every algorithm one tick at a time, so the cheaper algorithm finishes first, whatever the Python runtime is doing. The result is a count of operations, not seconds.

## Demo

A race of all seven algorithms on 40 shuffled numbers (`algo-race --report -n 40`):

```
rank  algorithm  ticks  compares  writes  sorted
----  ---------  -----  --------  ------  ------
   1  quick        242       180      62  yes
   2  shell        354       200     154  yes
   3  merge        416       176     240  yes
   4  heap         490       310     180  yes
   5  selection    816       780      36  yes
   6  insertion    872       436     436  yes
   7  bubble      1165       765     400  yes
```

The same race on input that is already sorted (`--scenario sorted`). Bubble and insertion sort finish after one pass, while quicksort with a last-element pivot degrades to the full `n(n-1)/2` comparisons:

```
rank  algorithm  ticks  compares  writes  sorted
----  ---------  -----  --------  ------  ------
   1  bubble        39        39       0  yes
   2  insertion     39        39       0  yes
   3  shell        122       122       0  yes
   4  merge        364       124     240  yes
   5  heap         523       321     202  yes
   6  selection    780       780       0  yes
   7  quick        780       780       0  yes
```

A frame frozen after 60 ticks (`algo-race --snapshot 60 -n 24 --algos bubble,quick,merge --no-color`), the same view you get animated in a terminal:

```
bubble                     quick                      merge
60 ticks, running          60 ticks, running          60 ticks, running
  ▂     ▄      ▆       █             ▂          ▄▆█     ▂█   ▄         ▆
 ▄█     █   █▂ █     ▆ █             █  █▂    ▄▆███    ▄██   █       ▂ █     ▆
 ██▄    █   ██▂█▆█   █ █        ▄    █  ██▂▆█ █████    ███  ▄█     ▂▂█▆█ █   █
████ ▆▄ █   ██████ ▂ █ █        █ ▆▄ █ ██████▂█████   ████ ▆██   ▄ █████ █ ▂ █
████▄██▆█ █ ██████ █ █▂█       ▂█▄██▆██████████████   ████▄███ ▆██ █████ █ █▂█
█████████▂█▄████████▆███   ▂▄█▆████████████████████   ████████▂███▄███████▆███

rank  algorithm  ticks  compares  writes  sorted
----  ---------  -----  --------  ------  -------
   -  bubble        60        32      28  running
   -  quick         60        49      11  running
   -  merge         60        22      38  running
```

## Install and run

```
pip install .
algo-race                        # animated race of all algorithms (in a terminal)
algo-race --scenario reversed -n 60 --algos bubble,merge,quick
algo-race --report               # only the ranking table, no animation
```

Without installing: `python3 -m algo_race ...` from the repo root.

| Option | Meaning |
|---|---|
| `-n, --size` | items to sort, 1 to 400 (default 32) |
| `--scenario` | `random`, `sorted`, `reversed`, `nearly-sorted`, `few-unique` |
| `--seed` | random seed; the same seed gives the same race |
| `--algos` | comma-separated list (default all): bubble, insertion, selection, merge, quick, heap, shell |
| `--fps`, `--ticks-per-frame` | animation speed |
| `--report` | print only the ranking table |
| `--snapshot TICK` | print one frame after TICK ticks and the table, then exit |
| `--no-color` | plain text (also set when `NO_COLOR` is set or output is not a terminal) |
| `--list` | list algorithms and scenarios |

When output is not a terminal (a pipe or a file) the animation is skipped and only the table is printed. Exit code 2 means a bad argument; exit code 1 would mean an algorithm returned unsorted data (a bug).

## How the cost is counted

- One tick per comparison and one per swap or write back into the list. Reading costs nothing.
- `compares` and `writes` in the table show where each algorithm spends its ticks: selection sort does few writes but many compares, merge sort does the opposite.
- Merge sort is bottom-up and copies each run to a scratch list; those copies are not counted, only the writes back.
- Quicksort uses a Lomuto partition with the last element as pivot, so it is quadratic on sorted and reversed input. That is deliberate: the race shows why pivot choice matters.
- The ranking is by ticks, with ties kept in the order you gave on `--algos`.

## Tests

```
python3 -W error -m unittest discover -s tests -v
```

27 tests cover every algorithm against many inputs (empty, single, duplicates, reversed), the exact operation counts for sorted input, the scenarios, the race ranking, rendering and the command line.

## Roadmap

- Heap and merge variants with a visible auxiliary array
- A `--compare-sizes` mode that plots ticks against n
- Radix and counting sort

MIT licensed.
