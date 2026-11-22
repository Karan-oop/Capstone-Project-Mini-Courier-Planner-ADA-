"""
Phase 3a - City graph and Dijkstra's shortest paths.

The city is a weighted, undirected graph stored as an ADJACENCY LIST:

    adj = { "D":  [("C1", 4.0), ("C2", 2.5)],
            "C1": [("D", 4.0), ...], ... }

Nodes are delivery points (the depot is usually "D"), edge weights are road
distances in km. Adjacency lists use O(V + E) memory, which suits sparse
road networks far better than an O(V^2) matrix.

Dijkstra's algorithm with a binary heap (heapq):
    Time  O((V + E) log V)     Space O(V)
It needs non-negative edge weights - true for road distances.
"""

import csv
import heapq
import math
from typing import Dict, Iterable, List, Optional, Tuple


class Graph:
    def __init__(self, directed: bool = False):
        self.directed = directed
        self.adj: Dict[str, List[Tuple[str, float]]] = {}

    def add_node(self, node: str) -> None:
        self.adj.setdefault(node, [])

    def add_edge(self, u: str, v: str, w: float) -> None:
        if w < 0:
            raise ValueError(f"negative edge weight {u}-{v}: Dijkstra needs w >= 0")
        self.add_node(u)
        self.add_node(v)
        self.adj[u].append((v, float(w)))
        if not self.directed:
            self.adj[v].append((u, float(w)))

    @property
    def nodes(self) -> List[str]:
        return list(self.adj)

    def edge_count(self) -> int:
        e = sum(len(n) for n in self.adj.values())
        return e if self.directed else e // 2

    def neighbors(self, u: str) -> Iterable[Tuple[str, float]]:
        return self.adj.get(u, [])

    @classmethod
    def from_edges(cls, edges: Iterable[Tuple[str, str, float]],
                   directed: bool = False) -> "Graph":
        g = cls(directed)
        for u, v, w in edges:
            g.add_edge(u, v, w)
        return g

    @classmethod
    def from_csv(cls, path: str, directed: bool = False) -> "Graph":
        """CSV columns: from,to,distance_km"""
        g = cls(directed)
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                g.add_edge(row["from"].strip(), row["to"].strip(),
                           float(row["distance_km"]))
        return g

    def describe(self, limit: int = 12) -> str:
        lines = [f"Graph: {len(self.adj)} nodes, {self.edge_count()} edges (adjacency list)"]
        for i, (u, nbrs) in enumerate(self.adj.items()):
            if i == limit:
                lines.append(f"  ... ({len(self.adj) - limit} more nodes)")
                break
            lines.append(f"  {u:>5} -> " + ", ".join(f"{v}({w:g})" for v, w in nbrs))
        return "\n".join(lines)


def dijkstra(graph: Graph, source: str) -> Tuple[Dict[str, float], Dict[str, Optional[str]]]:
    """Single-source shortest paths.

    Returns (dist, prev): dist[v] = shortest km from source to v
    (math.inf if unreachable) and prev[v] = previous node on that path.
    """
    if source not in graph.adj:
        raise KeyError(f"unknown node {source!r}")
    dist = {v: math.inf for v in graph.adj}
    prev: Dict[str, Optional[str]] = {v: None for v in graph.adj}
    dist[source] = 0.0
    heap = [(0.0, source)]
    visited = set()

    while heap:
        d, u = heapq.heappop(heap)
        if u in visited:          # stale heap entry (lazy deletion)
            continue
        visited.add(u)
        for v, w in graph.neighbors(u):
            nd = d + w
            if nd < dist[v]:      # relaxation
                dist[v] = nd
                prev[v] = u
                heapq.heappush(heap, (nd, v))
    return dist, prev


def reconstruct_path(prev: Dict[str, Optional[str]], source: str, target: str) -> List[str]:
    """Follow prev[] pointers back from target to source."""
    if source == target:
        return [source]
    if prev.get(target) is None:
        return []                 # unreachable
    path = [target]
    while path[-1] != source:
        path.append(prev[path[-1]])
    path.reverse()
    return path


def floyd_warshall(graph: Graph) -> Dict[str, Dict[str, float]]:
    """All-pairs shortest paths, O(V^3). Only used to cross-check Dijkstra
    in the tests (it is far slower than repeated Dijkstra on sparse graphs)."""
    nodes = graph.nodes
    d = {u: {v: (0.0 if u == v else math.inf) for v in nodes} for u in nodes}
    for u in nodes:
        for v, w in graph.neighbors(u):
            d[u][v] = min(d[u][v], w)
    for k in nodes:
        dk = d[k]
        for i in nodes:
            di = d[i]
            dik = di[k]
            if dik == math.inf:
                continue
            for j in nodes:
                if dik + dk[j] < di[j]:
                    di[j] = dik + dk[j]
    return d
