"""
Random dataset generator (reproducible with a seed).

City graph: customers C1..Cn and a depot D are placed at random (x, y)
points in a square city. A random spanning tree guarantees the graph is
connected; extra short edges between nearby points make it road-like.
Edge weight = Euclidean distance * 1.2 (roads are not straight), rounded.

Run as a script to regenerate the bundled datasets:
    python -m courier.generator
"""

import heapq
import math
import os
import random
from typing import List, Tuple

from .io_utils import save_edges, save_parcels
from .models import Parcel


def generate_city(n_customers: int, extra_edges_per_node: int = 2,
                  size_km: float = 12.0, seed: int = 0) -> List[Tuple[str, str, float]]:
    rng = random.Random(seed)
    names = ["D"] + [f"C{i}" for i in range(1, n_customers + 1)]
    pos = {n: (rng.uniform(0, size_km), rng.uniform(0, size_km)) for n in names}
    pos["D"] = (size_km / 2, size_km / 2)              # depot in the centre

    def road(a, b):
        (x1, y1), (x2, y2) = pos[a], pos[b]
        return round(1.2 * math.hypot(x1 - x2, y1 - y2) + 0.1, 1)

    edges, seen = [], set()

    def add(a, b):
        key = tuple(sorted((a, b)))
        if a != b and key not in seen:
            seen.add(key)
            edges.append((a, b, road(a, b)))

    # random spanning tree: connect each new node to its nearest earlier node
    tail = names[1:]
    rng.shuffle(tail)
    order = ["D"] + tail
    for i in range(1, len(order)):
        new = order[i]
        nearest = min(order[:i], key=lambda o: road(new, o))
        add(new, nearest)
    # extra edges to a few nearby nodes
    for a in names:
        nearby = heapq.nsmallest(extra_edges_per_node, (b for b in names if b != a),
                                 key=lambda b: road(a, b))
        for b in nearby:
            add(a, b)
    return edges


def generate_parcels(n_parcels: int, n_customers: int, seed: int = 0) -> List[Parcel]:
    rng = random.Random(seed + 1)
    parcels = []
    for i in range(1, n_parcels + 1):
        parcels.append(Parcel(
            pid=f"P{i:04d}" if n_parcels >= 1000 else f"P{i:03d}",
            destination=f"C{rng.randint(1, n_customers)}",
            weight=rng.randint(1, 20),
            priority=rng.choices([1, 2, 3, 4, 5], weights=[2, 3, 3, 2, 1])[0],
            deadline=rng.choice([2, 4, 6, 8, 12, 24]),
        ))
    return parcels


DATASETS = {
    # name: (customers, parcels, seed)
    "medium": (30, 60, 7),
    "large": (200, 500, 11),
}


def main():
    here = os.path.join(os.path.dirname(__file__), "..", "data")
    for name, (nc, np_, seed) in DATASETS.items():
        save_edges(os.path.join(here, f"{name}_edges.csv"), generate_city(nc, seed=seed))
        save_parcels(os.path.join(here, f"{name}_parcels.csv"), generate_parcels(np_, nc, seed=seed))
        print(f"wrote data/{name}_edges.csv and data/{name}_parcels.csv "
              f"({nc} customers, {np_} parcels)")


if __name__ == "__main__":
    main()
