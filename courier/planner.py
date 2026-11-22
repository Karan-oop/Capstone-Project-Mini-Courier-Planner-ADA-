"""
The integrated Mini-Courier Planner (ties all phases together).

Pipeline for a list of parcels and a city graph:

    parcels --(1) merge sort by deadline/priority--> dispatch queue
    repeat until the queue is empty:
        (2) 0/1 knapsack DP picks the best parcel set for the van capacity
        (3) Dijkstra from the depot + each stop -> shortest-path matrix
        (4) nearest-neighbour TSP builds the visiting order
        (5) 2-opt improves the tour; tour expanded into real road path
        (6) arrival times are simulated, late parcels are flagged
        remove delivered parcels from the queue; the next trip is given to
        the van that becomes free first (min-heap of van return times)

Each step is timed with time.perf_counter() for Phase 4.
"""

import heapq
import math
import time
from dataclasses import dataclass, field
from typing import Dict, List, Sequence

from .graph import Graph
from .knapsack import knapsack_01
from .models import Parcel, Stop, Trip
from .sorting import merge_sort, parcel_priority_key
from .tsp import build_distance_matrix, expand_tour, nearest_neighbor_tour, tour_length, two_opt

STEP_NAMES = ["sorting", "knapsack", "dijkstra", "nn_tsp", "two_opt"]


@dataclass
class PlanConfig:
    depot: str = "D"
    capacity_kg: int = 50
    speed_kmph: float = 30.0
    service_hours: float = 0.1       # time to hand over parcels at a stop
    loading_hours: float = 0.25      # time to load the van at the depot
    use_two_opt: bool = True
    vehicles: int = 1                # identical vans; each trip goes to the van free first
    # Optimisation: the knapsack only looks at the most urgent parcels at the
    # front of the sorted queue, up to `window_factor` x capacity kg.
    # 0 = consider the whole queue (pure value maximisation).
    window_factor: float = 0.0
    # Optimisation: remember Dijkstra results per source across trips.
    cache_paths: bool = True


@dataclass
class PlanResult:
    sorted_parcels: List[Parcel]
    trips: List[Trip]
    unassigned: List[Parcel]
    timings: Dict[str, float] = field(default_factory=dict)

    @property
    def total_km(self) -> float:
        return sum(t.route_km for t in self.trips)

    @property
    def late(self) -> List[Parcel]:
        return [p for t in self.trips for p in t.late_parcels]


def candidate_window(queue: Sequence[Parcel], capacity: int, factor: float) -> List[Parcel]:
    """Prefix of the (already sorted) queue whose total weight first reaches
    factor * capacity. Because the queue is sorted by deadline, this keeps
    the knapsack focused on urgent parcels and shrinks n in O(n*W)."""
    if factor <= 0:
        return list(queue)
    limit = factor * capacity
    window, total = [], 0
    for p in queue:
        window.append(p)
        total += p.weight
        if total >= limit:
            break
    return window


def plan_deliveries(parcels: Sequence[Parcel], graph: Graph,
                    config: PlanConfig = PlanConfig()) -> PlanResult:
    if config.depot not in graph.adj:
        raise KeyError(f"depot {config.depot!r} is not a node of the graph")
    for p in parcels:
        if p.destination not in graph.adj:
            raise KeyError(f"{p.pid}: destination {p.destination!r} not in graph")

    timings = {s: 0.0 for s in STEP_NAMES}

    # (1) prioritise: earliest deadline first, then highest priority
    t0 = time.perf_counter()
    queue = merge_sort(parcels, key=parcel_priority_key)
    timings["sorting"] = time.perf_counter() - t0
    sorted_parcels = list(queue)

    # parcels that can never fit in the van
    unassigned = [p for p in queue if p.weight > config.capacity_kg]
    queue = [p for p in queue if p.weight <= config.capacity_kg]

    trips: List[Trip] = []
    vans = [(0.0, v) for v in range(1, max(1, config.vehicles) + 1)]   # (free at, van id)
    heapq.heapify(vans)
    path_cache = {} if config.cache_paths else None
    while queue:
        tt = {}
        # (2) box filling - optimal subset for this trip
        candidates = candidate_window(queue, config.capacity_kg, config.window_factor)
        t0 = time.perf_counter()
        ks = knapsack_01(candidates, config.capacity_kg)
        tt["knapsack"] = time.perf_counter() - t0
        chosen = ks.chosen
        if not chosen:             # cannot happen while all weights <= capacity
            break
        stops = list(dict.fromkeys(p.destination for p in chosen))  # unique, keeps order
        points = [config.depot] + [s for s in stops if s != config.depot]

        # (3) shortest paths between depot and all stops
        t0 = time.perf_counter()
        dist, prevs = build_distance_matrix(graph, points, path_cache)
        tt["dijkstra"] = time.perf_counter() - t0
        for s in points:
            if dist[config.depot][s] == math.inf:
                raise ValueError(f"stop {s!r} is unreachable from the depot")

        # (4) nearest-neighbour route
        t0 = time.perf_counter()
        tour = nearest_neighbor_tour(config.depot, points, dist)
        tt["nn_tsp"] = time.perf_counter() - t0
        nn_km = tour_length(tour, dist)

        # (5) 2-opt improvement
        t0 = time.perf_counter()
        if config.use_two_opt:
            tour = two_opt(tour, dist)
        tt["two_opt"] = time.perf_counter() - t0
        route_km = tour_length(tour, dist)
        full_path = expand_tour(tour, prevs)

        # (6) simulate the trip to get arrival times and check deadlines
        clock, van = heapq.heappop(vans)
        start = clock + config.loading_hours
        km = 0.0
        stop_objs, late = [], []
        by_node: Dict[str, List[Parcel]] = {}
        for p in chosen:
            by_node.setdefault(p.destination, []).append(p)
        for idx in range(1, len(tour) - 1):
            km += dist[tour[idx - 1]][tour[idx]]
            arrival = start + km / config.speed_kmph + (idx - 1) * config.service_hours
            node_parcels = by_node.get(tour[idx], [])
            stop_objs.append(Stop(tour[idx], round(km, 2), round(arrival, 2), node_parcels))
            late.extend(p for p in node_parcels if arrival > p.deadline)
        late.extend(p for p in by_node.get(config.depot, []) if start > p.deadline)
        back = start + route_km / config.speed_kmph + len(stop_objs) * config.service_hours
        heapq.heappush(vans, (back, van))

        trips.append(Trip(
            number=len(trips) + 1, parcels=chosen, total_weight=ks.total_weight,
            total_value=ks.best_value, stop_order=tour, full_path=full_path,
            route_km=round(route_km, 2), start_hour=round(start, 2), stops=stop_objs,
            late_parcels=late, timings=tt, nn_route_km=round(nn_km, 2), vehicle=van,
        ))
        for k, v in tt.items():
            timings[k] += v

        chosen_ids = {p.pid for p in chosen}
        queue = [p for p in queue if p.pid not in chosen_ids]

    return PlanResult(sorted_parcels, trips, unassigned, timings)
