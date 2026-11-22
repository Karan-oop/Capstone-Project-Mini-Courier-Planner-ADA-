"""
Phase 3b - Route maker (Travelling Salesman approximation).

Once the parcels for a trip are known, the van must leave the depot, visit
every destination once and come back - the Travelling Salesman Problem
(TSP), which is NP-hard. We therefore use approximation:

1. Distance matrix: run Dijkstra from the depot and from every stop.
   k stops -> (k+1) runs of O((V+E) log V). Distances are real road
   distances (shortest paths), so the matrix satisfies the triangle
   inequality (metric closure).

2. Nearest-Neighbour heuristic: start at the depot, repeatedly go to the
   closest unvisited stop, finally return to the depot.  O(k^2).
   Fast and simple but can be ~25% (worst case O(log k)x) longer than optimal.

3. 2-opt local improvement (optimisation): reverse a segment of the tour
   whenever that shortens it, until no improving move exists.
   O(k^2) per pass.

4. Held-Karp exact DP (only for k <= 12): O(2^k * k^2). Used to measure how
   close the heuristics are to the true optimum on small trips.
"""

import math
from typing import Dict, List, Sequence, Tuple

from .graph import Graph, dijkstra, reconstruct_path

DistMatrix = Dict[str, Dict[str, float]]


def build_distance_matrix(graph: Graph, points: Sequence[str],
                          cache: Dict[str, tuple] = None) -> Tuple[DistMatrix, Dict[str, dict]]:
    """Shortest-path distances between every pair of `points`.
    Also returns the Dijkstra `prev` maps so paths can be expanded later.

    `cache` (optional dict) memoises Dijkstra results per source node, so a
    node that appears in several trips (always the depot) is solved once."""
    matrix: DistMatrix = {}
    prevs: Dict[str, dict] = {}
    for p in points:
        if cache is not None and p in cache:
            dist, prev = cache[p]
        else:
            dist, prev = dijkstra(graph, p)
            if cache is not None:
                cache[p] = (dist, prev)
        prevs[p] = prev
        matrix[p] = {q: dist[q] for q in points}
    return matrix, prevs


def tour_length(tour: Sequence[str], dist: DistMatrix) -> float:
    return sum(dist[tour[i]][tour[i + 1]] for i in range(len(tour) - 1))


def nearest_neighbor_tour(start: str, stops: Sequence[str], dist: DistMatrix) -> List[str]:
    """Closed tour start -> ... -> start using the nearest-neighbour rule.
    Ties are broken by node id so the result is deterministic."""
    unvisited = set(stops) - {start}
    tour = [start]
    current = start
    while unvisited:
        nxt = min(unvisited, key=lambda s: (dist[current][s], s))
        if dist[current][nxt] == math.inf:
            raise ValueError(f"stop {nxt!r} is unreachable from {current!r}")
        tour.append(nxt)
        unvisited.remove(nxt)
        current = nxt
    tour.append(start)
    return tour


def two_opt(tour: Sequence[str], dist: DistMatrix) -> List[str]:
    """Improve a closed tour (first == last == depot) with 2-opt moves."""
    best = list(tour)
    n = len(best)
    improved = True
    while improved:
        improved = False
        for i in range(1, n - 2):
            for j in range(i + 1, n - 1):
                a, b = best[i - 1], best[i]
                c, d = best[j], best[j + 1]
                delta = (dist[a][c] + dist[b][d]) - (dist[a][b] + dist[c][d])
                if delta < -1e-9:
                    best[i:j + 1] = reversed(best[i:j + 1])
                    improved = True
    return best


def held_karp(start: str, stops: Sequence[str], dist: DistMatrix) -> Tuple[float, List[str]]:
    """Exact TSP by dynamic programming over subsets (Held-Karp)."""
    nodes = [s for s in dict.fromkeys(stops) if s != start]
    k = len(nodes)
    if k == 0:
        return 0.0, [start, start]
    if k > 12:
        raise ValueError("Held-Karp is exponential; use it only for <= 12 stops")
    # C[(mask, j)] = (cost, parent): shortest path from start visiting set
    # `mask` and ending at nodes[j]
    C = {}
    for j in range(k):
        C[(1 << j, j)] = (dist[start][nodes[j]], -1)
    for size in range(2, k + 1):
        for mask in range(1 << k):
            if bin(mask).count("1") != size:
                continue
            for j in range(k):
                if not mask & (1 << j):
                    continue
                prev_mask = mask ^ (1 << j)
                best = (math.inf, -1)
                for i in range(k):
                    if prev_mask & (1 << i):
                        cost = C[(prev_mask, i)][0] + dist[nodes[i]][nodes[j]]
                        if cost < best[0]:
                            best = (cost, i)
                C[(mask, j)] = best
    full = (1 << k) - 1
    best_cost, last = min((C[(full, j)][0] + dist[nodes[j]][start], j) for j in range(k))
    # rebuild the tour
    order, mask, j = [], full, last
    while j != -1:
        order.append(nodes[j])
        mask, j = mask ^ (1 << j), C[(mask, j)][1]
    order.reverse()
    return best_cost, [start] + order + [start]


def expand_tour(tour: Sequence[str], prevs: Dict[str, dict]) -> List[str]:
    """Turn a tour of stops into the full node-by-node road path."""
    full = [tour[0]]
    for a, b in zip(tour, tour[1:]):
        leg = reconstruct_path(prevs[a], a, b)
        full.extend(leg[1:])
    return full
