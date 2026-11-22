# Phase 1 — Courier Problem Design and Planning

## 1. Problem statement

A courier company has one depot and a set of customers in a city. Every
morning it receives a list of parcels. Each van has a weight limit. The planner
must decide:

1. **In which order** parcels should be considered (urgent first).
2. **Which parcels** go into the van on each trip, so the most valuable,
   urgent load is carried without exceeding capacity.
3. **Which route** the van should drive so all stops of a trip are visited and
   the van returns to the depot with as little driving as possible.

It must also report how long each algorithmic step takes as the input grows.

## 2. Data design

### Parcel attributes (`data/*_parcels.csv`)

| Column        | Type | Meaning                                                    |
|---------------|------|------------------------------------------------------------|
| `parcel_id`   | str  | unique id, e.g. `P01`                                      |
| `destination` | str  | node id of the delivery point in the city graph            |
| `weight_kg`   | int  | weight in whole kg (integers are required by the 0/1 knapsack DP) |
| `priority`    | int  | 1 = low … 5 = critical (medicine, legal documents)          |
| `deadline_hr` | int  | must arrive within this many hours after dispatch          |

Derived **value** used by the knapsack (in `courier/models.py`):

```
value = 10 × priority + max(0, 24 − deadline_hr)
```

So a priority-5 parcel due in 2 h is worth 72, a priority-1 parcel due in 24 h is worth 10.

### Delivery points and graph format (`data/*_edges.csv`)

```
from,to,distance_km
D,C1,4
D,C3,3
C3,C6,7
...
```

* Nodes: the depot `D` and customers `C1 … Cn`.
* Edges: two-way roads with a non-negative distance in km.
* In memory: **adjacency list** `dict[node] -> list[(neighbour, km)]`,
  O(V + E) space. Road networks are sparse (E ≈ 2–3·V), so a V×V matrix would waste memory.

### Small hand-made dataset (`data/small_*`)

![small city graph](../results/small_graph_routes.png)

The graph has 9 nodes and 15 roads (`data/small_edges.csv`); the picture above also shows the 3 trips
the planner produces. The small dataset was built so
that the direct road `D–C6` (12 km) is **longer** than `D–C3–C6` (10 km). This shows that
Dijkstra matters: a naive "use the direct road" approach gives the wrong distance.

Larger datasets (`medium`: 31 nodes / 60 parcels, `large`: 201 nodes / 500
parcels) are produced by `courier/generator.py` with fixed random seeds, so they can be reproduced.

## 3. Algorithm selection

| Sub-problem | Algorithm | Why this one | Complexity |
|---|---|---|---|
| Prioritise parcels | **Merge sort** on key `(deadline ↑, priority ↓, weight ↑, id)` | Guaranteed O(n log n) even on adversarial input; **stable**, so equal-key parcels keep their input order. Insertion, quick and heap sort are also implemented and compared. | O(n log n) time, O(n) space |
| Fill the van | **0/1 knapsack, dynamic programming** | A parcel cannot be split, so the greedy value/weight rule is not optimal (the tests show a counter-example). The DP is exact, and n·W is small (W = van capacity in kg). | O(n·W) time and space |
| Distances between stops | **Dijkstra** with a binary heap (`heapq`) | All road lengths are non-negative. It is faster than Bellman-Ford O(VE) and Floyd-Warshall O(V³) when we only need paths from the depot and a few stops. | O((V+E) log V) per source |
| Visit order of a trip | **Nearest-neighbour TSP** approximation | TSP is NP-hard. NN is simple, O(k²), and usually within about 25% of optimal. | O(k²) |
| Route improvement | **2-opt** local search | Removes crossing edges in the NN tour. It is cheap for trip-sized k. | O(k²) per pass |
| Quality check | **Held-Karp** exact DP (k ≤ 12) | Gives the true optimum, so we can measure how good NN and 2-opt are. | O(2ᵏ·k²) |

## 4. How the pieces work together

```
parcels.csv ──► [1] MERGE SORT (deadline, priority) ──► dispatch queue
                                                            │
edges.csv ──► adjacency-list Graph                          ▼
                     │                     ┌──► [2] 0/1 KNAPSACK DP on queue
                     │                     │        → best parcel set ≤ capacity
                     │                     │                │ unique destinations
                     │                     │                ▼
                     └────────────────────►│     [3] DIJKSTRA from depot + each stop
                                           │        → k×k shortest-distance matrix
                                           │                ▼
                                           │     [4] NEAREST-NEIGHBOUR tour D→…→D
                                           │                ▼
                                           │     [5] 2-OPT improvement, expand to road path
                                           │                ▼
                                           │     [6] simulate: arrival times, late parcels
                                           │                │
                                           └── remove delivered parcels, give the next
                                               trip to the van that is free first (min-heap)
```

### Route-planning logic in words

1. The van takes the knapsack-selected parcels. Their destinations (without duplicates) and the
   depot are the **points** of the trip.
2. Dijkstra runs from every point. The distances between points are real
   shortest road distances, so the matrix obeys the triangle inequality.
3. Nearest neighbour: from the depot, always drive to the closest unvisited point,
   then return to the depot.
4. 2-opt reverses any segment of the tour whenever that makes it shorter.
5. Each leg of the tour is expanded back into real road nodes using Dijkstra's
   `prev` pointers. For example, `D → C8` becomes `D → C3 → C6 → C8`.
6. Arrival time at each stop = departure + km / speed + service time of earlier
   stops. A parcel is **late** if its arrival time is after its deadline.

### Assumptions

* All vans are identical, start at the depot and drive at a constant average speed
  (default 30 km/h). Loading takes 0.25 h per trip and each stop takes 0.1 h.
* Roads are two-way. Distances are fixed (no live traffic).
* A parcel heavier than the van capacity is reported as *unassignable*
  and is not dropped silently.
