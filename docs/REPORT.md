# Mini-Courier Planner — Final Report

Course: Analysis & Design of Algorithms (ETCCAD301). This report covers Phases 2–5.
Phase 1 (problem design) is in [`DESIGN.md`](DESIGN.md).

All numbers below come from the files in [`results/`](../results). You can reproduce them
with the commands in the [README](../README.md#execution-steps).

---

## Phase 2 — Package prioritisation and box filling

### 2.1 Sorting parcels (merge sort)

Key: **deadline ascending, then priority descending, then weight, then id.** Output for the small
dataset (from [`trace_small.txt`](../results/trace_small.txt)):

```
  # parcel  dest     kg  prio  deadline  value
  1 P12     C4        2     5        2h     72
  2 P01     C1        8     5        2h     72
  3 P03     C5        5     4        3h     61
  4 P05     C8        7     5        4h     70
  5 P02     C4       12     3        4h     50
  6 P08     C6        9     4        6h     58
  ...
 12 P10     C1        3     1       24h     10
```

P12 and P01 have the same deadline and the same priority, so the lighter parcel (P12) comes first.

**Why merge sort:** it is O(n log n) in the worst case and it is **stable**. Quick sort is
O(n²) in the worst case, and heap sort is not stable. Insertion sort is O(n²). It is fine for
12 parcels, but at 5,000 parcels it takes about **5 seconds** compared with about **0.1 s** for the
O(n log n) sorts (see Phase 4).

### 2.2 Box filling (0/1 knapsack DP)

Van capacity is 40 kg. The 12 parcels weigh 92 kg in total, so not all fit. The DP table
`dp[i][c]` is the best value using the first *i* sorted parcels with capacity *c*. Some
columns are hidden below; the full table is in the trace.

![DP table](../screenshots/03_knapsack_dp.png)

* **Optimal value = 391**, weight 38 / 40 kg.
* **Selected parcels (packing plan, trip 1):** P12, P01, P03, P05, P08, P07, P10.
* Backtracking rule: if `dp[i][c] ≠ dp[i-1][c]`, parcel *i* was taken, and *c* is reduced by its weight.

The remaining parcels go into trips 2 and 3 in the same way:

| Trip | Parcels | Weight | Value |
|---|---|---|---|
| 1 | P12, P01, P03, P05, P08, P07, P10 | 38 kg | 391 |
| 2 | P02, P11, P06, P09 | 39 kg | 138 |
| 3 | P04 | 15 kg | 36 |

**Why DP and not greedy:** on this input, the greedy value/weight rule happens to reach 391 too.
The test `test_greedy_can_be_suboptimal` shows a case where greedy gets 160 and DP gets the
optimal 220. Correctness was also checked against brute force (2ⁿ subsets) on 60 random cases.

---

## Phase 3 — Route maker and graph processing

### 3.1 Graph representation

Adjacency list, `dict[node] → [(neighbour, km), …]`:

```
Graph: 9 nodes, 15 edges (adjacency list)
      D -> C1(4), C2(6), C3(3), C6(12)
     C1 -> D(4), C2(3), C4(5)
     C3 -> D(3), C2(5), C6(7)
     C6 -> D(12), C3(7), C7(4), C8(3)
     ...
```

### 3.2 Dijkstra shortest paths from the depot

```
  D -> C3        3.0 km   path: D -> C3
  D -> C1        4.0 km   path: D -> C1
  D -> C2        6.0 km   path: D -> C2
  D -> C4        9.0 km   path: D -> C1 -> C4
  D -> C5       10.0 km   path: D -> C2 -> C5
  D -> C6       10.0 km   path: D -> C3 -> C6     <- beats the direct 12 km road
  D -> C8       13.0 km   path: D -> C3 -> C6 -> C8
  D -> C7       14.0 km   path: D -> C3 -> C6 -> C7
```

### 3.3 Final routes (nearest neighbour + 2-opt)

![routes](../results/small_graph_routes.png)

| Trip | Stop order (TSP tour) | Route length | NN only | Optimal (Held-Karp) |
|---|---|---|---|---|
| 1 | D → C3 → C6 → C8 → C5 → C4 → C1 → D | **35 km** | 43 km | 35 km |
| 2 | D → C2 → C5 → C4 → C8 → D | **38 km** | 38 km | 38 km |
| 3 | D → C7 → D | **28 km** | 28 km | 28 km |

**Route-length calculation for trip 1**, leg by leg with Dijkstra distances:
D→C3 3 + C3→C6 7 + C6→C8 3 + C8→C5 11 (C8→C7→C5) + C5→C4 2 + C4→C1 5 + C1→D 4 = **35 km**.
The expanded road path is `D → C3 → C6 → C8 → C7 → C5 → C4 → C1 → D`.

In trip 1, nearest neighbour produced `D → C3 → C1 → C4 → C5 → C6 → C8 → D` (43 km): after C3 it
went west to C1 and later had to cross the city back to C6. 2-opt reversed parts of the tour
and saved 8 km (18.6%). The result equals the exact optimum.

**Arrival times and deadlines (trip 1).** The van leaves at 0.25 h and drives at 30 km/h, with
6 minutes at each stop:

| Stop | km | Arrival | Parcels | Deadline | On time |
|---|---|---|---|---|---|
| C3 | 3 | 0.35 h | P07 | 6 h | ✔ |
| C6 | 10 | 0.68 h | P08 | 6 h | ✔ |
| C8 | 13 | 0.88 h | P05 | 4 h | ✔ |
| C5 | 24 | 1.35 h | P03 | 3 h | ✔ |
| C4 | 26 | 1.52 h | P12 | 2 h | ✔ |
| C1 | 31 | 1.78 h | P01, P10 | 2 h / 24 h | ✔ |

**Small dataset total: 3 trips, 101 km, 12/12 parcels delivered, 0 late.**

---

## Phase 4 — Performance testing and optimisation

### 4.1 Test datasets

| Dataset | Nodes | Roads | Parcels | Source |
|---|---|---|---|---|
| small | 9 | 15 | 12 | hand-made, designed so Dijkstra matters |
| medium | 31 | 49 | 60 | `generator.py`, seed 7 |
| large | 201 | 313 | 500 | `generator.py`, seed 11 |
| benchmark | up to 3,001 | up to 4,970 | up to 20,000 | generated inside `benchmark.py` |

### 4.2 Correctness evidence (19 automated tests, all passing)

Full output: [`results/test_report.txt`](../results/test_report.txt), screenshot
[`08_unit_tests.png`](../screenshots/08_unit_tests.png).

| Component | How it was verified |
|---|---|
| 4 sorting algorithms | equal to Python `sorted()` on empty, single, duplicate, sorted, reversed and random lists (n up to 500); merge-sort stability; input list not modified |
| Knapsack DP | textbook example; **60 random cases checked against brute force**; O(W)-space version gives the same value; chosen set is feasible and its value matches; capacity 0 |
| Dijkstra | known small-graph distances and paths; **equal to Floyd-Warshall** on 3 random 41-node graphs from 3 sources; path length equals the distance; unreachable node; negative edge rejected |
| TSP | every tour starts and ends at the depot and visits each stop once; 2-opt ≤ NN; 2-opt ≥ Held-Karp optimum; expanded road path length equals the tour length |
| Planner | no parcel lost or duplicated; every trip within capacity; every destination visited; overweight parcel reported; path cache gives an identical plan; more vans never increase lateness |

### 4.3 Runtime of each algorithm as input grows

Each time is the best of 5 runs, with Python's garbage collector off during timing (as in
Python's `timeit` module). Machine: Windows 11 laptop, Python 3.13.

| Sorting: n parcels | 100 | 1,000 | 2,000 | 5,000 | 20,000 |
|---|---|---|---|---|---|
| insertion sort | 0.27 ms | 32.9 ms | 125.6 ms | **4,962 ms** | (skipped) |
| merge sort | 0.17 ms | 2.4 ms | 14.4 ms | 103.5 ms | 234.9 ms |
| quick sort | 0.18 ms | 4.0 ms | 8.9 ms | 46.3 ms | 476.3 ms |
| heap sort | 0.18 ms | 2.5 ms | 20.1 ms | 78.3 ms | 537.1 ms |
| Python `sorted` (Timsort, written in C) | 0.03 ms | 0.4 ms | 2.6 ms | 7.4 ms | 52.2 ms |

![sorting](../results/chart_sorting.png)

From 1,000 to 5,000 parcels the input grows 5×. Insertion sort becomes about **150× slower**.
That is even more than the 5² = 25× that O(n²) predicts, because large lists also run into
memory and cache effects. The O(n log n) sorts grow far more slowly.
On this laptop the curves also show some timing noise around n = 2,000–5,000, which appeared in
every run. Even so, the gap between O(n²) and O(n log n) is very clear.

| Knapsack | time | | Knapsack | time |
|---|---|---|---|---|
| n=50, W=100 | 3.7 ms | | n=200, W=50 | 6.6 ms |
| n=200, W=100 | 16.3 ms | | n=200, W=200 | 11.8 ms |
| n=800, W=100 | 22.5 ms | | n=200, W=400 | 25.6 ms |
| n=1600, W=100 | 62.5 ms | | n=200, W=800 | 59.8 ms |

![knapsack](../results/chart_knapsack.png)

Runtime grows **linearly with the number of table cells n·(W+1)**, as O(n·W) predicts. This is
pseudo-polynomial: it depends on the value of W, not just the input size.

| Dijkstra: V (E) | 101 (162) | 501 (805) | 1,001 (1,616) | 2,001 (3,281) | 3,001 (4,970) |
|---|---|---|---|---|---|
| time | 0.27 ms | 1.53 ms | 3.34 ms | 8.16 ms | 12.98 ms |

![dijkstra](../results/chart_dijkstra.png)

The curve is close to linear with a slight upward bend, which matches O((V+E) log V).

### 4.4 Route quality vs the exact optimum

There were 20 random trips per size on a 301-node city. Each tour was compared with the
Held-Karp optimum:

| stops k | 3 | 5 | 7 | 9 | 11 |
|---|---|---|---|---|---|
| NN, % above optimum | 1.4% | 5.2% | 6.3% | 9.7% | 8.8% |
| NN + 2-opt, % above optimum | 0.0% | 0.0% | 1.2% | 0.9% | 0.4% |
| Held-Karp time | 0.1 ms | 0.7 ms | 2.4 ms | 21.8 ms | **130.5 ms** |
| NN + 2-opt time | 0.04 ms | 0.13 ms | 0.11 ms | 1.4 ms | 0.34 ms |

![tsp quality](../results/chart_tsp_quality.png)
![tsp runtime](../results/chart_tsp_runtime.png)

Nearest neighbour gets worse as trips grow. 2-opt brings it back to **within about 1% of optimal**
while staying under 1 ms. Held-Karp doubles with every extra stop (O(2ᵏk²)), so it would need
minutes for 20 stops. That is why the planner uses the heuristic and keeps Held-Karp only for checking.

### 4.5 Comparison of the major steps (end-to-end)

![pipeline](../results/chart_pipeline_steps.png)

| Config | Trips | km | Late | sort | knapsack | Dijkstra | NN | 2-opt |
|---|---|---|---|---|---|---|---|---|
| small, 1 van | 3 | 101.0 | 0 / 12 | 0.05 | 0.28 | 0.30 | 0.06 | 0.07 ms |
| medium, 1 van | 12 | 513.7 | 27 / 60 | 0.29 | 4.93 | 3.22 | 0.32 | 0.32 ms |
| large, 1 van | 45 | 3639.3 | 453 / 500 | 3.20 | **249.7** | 120.5 | 3.84 | 10.1 ms |

* Sorting is negligible because it runs **once**. Knapsack and Dijkstra run **once per trip**, so
  they dominate. On the large dataset the knapsack takes about 65% of the time: over 45 trips the
  shrinking queue (500 → 0 parcels) × 121 capacity columns adds up to about 1.0 million DP cells.
* The whole 500-parcel plan takes about **0.4 s**.

### 4.6 Optimisations implemented and measured

| Optimisation | Effect (measured) |
|---|---|
| **Dijkstra result cache.** The depot (and any repeat customer) is solved once and reused in later trips. | large: Dijkstra **361 ms → 120 ms (3× faster)**, identical routes (tested) |
| **2-opt after nearest neighbour** | large, 10 vans: **4000.1 km → 3639.3 km (−9.0%)** for about 10 ms extra |
| **Several vans** (`--vehicles`). Each trip goes to the van that is free first, using a min-heap. | medium: late 27 → 13 with 3 vans; large: late 453 → 236 with 10 vans |
| **Deadline window** (`--window 1.5`). The knapsack only sees the most urgent parcels at the front of the sorted queue, up to 1.5 × capacity. | knapsack time **327 ms → 28 ms (12×)** on large. Medium, 3 vans: late **13 → 5**, but distance +9%. Large, 10 vans: late 236 → 310 (worse). |

The window trade-off is worth explaining. Pure DP maximises *value*. The window makes packing
follow the *deadline order*. This helps when capacity is sufficient (medium). It hurts when the
fleet is overloaded (large), because the van keeps chasing parcels that will be late anyway.
So it stays an option, and is off by default.

**Why the large dataset still has late parcels:** 500 parcels need 3,639 km of driving, which is
about 121 van-hours at 30 km/h, while most deadlines are 2–12 h. Even 10 vans do not have enough
capacity. The planner reports this honestly instead of hiding it.

### 4.7 Suggested future improvements

1. **Cluster before packing.** The knapsack ignores geography, so one trip can cross the whole
   city. Grouping customers by area (for example k-means or sweep by angle around the depot), then running the knapsack
   per cluster, would cut kilometres.
2. **Time-aware value.** Recompute each parcel's urgency from the van's current departure time,
   and give no bonus to parcels that are already certain to be late.
3. **Smaller DP tables.** Divide weights by their GCD, or use 0.5 kg units only where needed, to
   shrink W. Use the O(W) single-row DP when only the value is needed.
4. **Faster shortest paths.** A* with a straight-line heuristic, or precomputing all-pairs once for
   small cities, avoids repeated Dijkstra runs.
5. **Better TSP improvement.** Or-opt / 3-opt moves, or Christofides (1.5-approximation) for a
   proven bound.
6. **Implementation speed.** Moving the DP inner loop to NumPy would give roughly 10–50× on the knapsack.

---

## Phase 5 — Demonstration and result explanation

### Screenshots

| | |
|---|---|
| Input and graph | ![](../screenshots/01_input_and_graph.png) |
| Sorted parcels | ![](../screenshots/02_sorting.png) |
| DP table and packing plan | ![](../screenshots/03_knapsack_dp.png) |
| Dijkstra paths | ![](../screenshots/04_dijkstra.png) |
| Trips and routes | ![](../screenshots/05_routes.png) |
| Summary and runtimes | ![](../screenshots/06_summary_runtime.png) |
| Large dataset (500 parcels, 10 vans) | ![](../screenshots/07_large_dataset_summary.png) |
| Unit tests | ![](../screenshots/08_unit_tests.png) |

These images are rendered directly from the saved program output in `results/*.txt` by
`tools/render_screenshots.py`. A terminal screenshot of `python main.py` shows the same text.

### Explaining the result

1. **Sorting** puts the 2-hour-deadline, priority-5 parcels (P12, P01) at the front.
2. The **knapsack** picks the 7 parcels worth 391 in 38 kg. Every urgent parcel is in trip 1,
   because the urgency bonus raises their value.
3. **Dijkstra** shows that C6 and the stops behind it (C7, C8) are best reached via C3,
   not by the direct 12 km road.
4. **Nearest neighbour + 2-opt** orders the 6 stops into a 35 km loop, which is optimal.
   Both 2 h-deadline parcels arrive by 1.78 h.
5. Trips 2 and 3 carry the rest. Every parcel is on time and the total is 101 km.

### Complexity summary

| Step | Time | Space |
|---|---|---|
| Merge sort | O(n log n) | O(n) |
| 0/1 knapsack DP (per trip) | O(n·W) | O(n·W) (O(W) value-only) |
| Dijkstra (per source) | O((V+E) log V) | O(V) |
| Distance matrix for k stops | O(k·(V+E) log V) | O(k²) |
| Nearest neighbour | O(k²) | O(k) |
| 2-opt (per pass) | O(k²) | O(k) |
| Held-Karp (checking only) | O(2ᵏ·k²) | O(2ᵏ·k) |
| **Whole plan, T trips** | O(n log n + T·(n·W + k(V+E) log V + k²)) | O(n·W + V + k²) |
