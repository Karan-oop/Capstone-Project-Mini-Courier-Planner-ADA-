"""
Correctness tests for every algorithm (run: python -m unittest -v).

Each fast algorithm is checked against a slow but obviously-correct
reference: Python's sorted(), brute-force knapsack, Floyd-Warshall and the
exact Held-Karp TSP.
"""

import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from courier.generator import generate_city, generate_parcels  # noqa: E402
from courier.graph import Graph, dijkstra, floyd_warshall, reconstruct_path  # noqa: E402
from courier.io_utils import load_parcels  # noqa: E402
from courier.knapsack import (knapsack_01, knapsack_brute_force,  # noqa: E402
                              knapsack_greedy_ratio, knapsack_value_only)
from courier.models import Parcel  # noqa: E402
from courier.planner import PlanConfig, candidate_window, plan_deliveries  # noqa: E402
from courier.sorting import SORTING_ALGORITHMS, merge_sort, parcel_priority_key  # noqa: E402
from courier.tsp import (build_distance_matrix, expand_tour, held_karp,  # noqa: E402
                         nearest_neighbor_tour, tour_length, two_opt)

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


class TestSorting(unittest.TestCase):
    def test_all_sorts_match_builtin(self):
        rng = random.Random(1)
        cases = [[], [5], [2, 1], [3, 3, 3], list(range(50)), list(range(50, 0, -1))]
        cases += [[rng.randint(-100, 100) for _ in range(n)] for n in (10, 101, 500)]
        for name, fn in SORTING_ALGORITHMS.items():
            for arr in cases:
                with self.subTest(algorithm=name, n=len(arr)):
                    self.assertEqual(fn(arr), sorted(arr))

    def test_input_not_modified(self):
        arr = [3, 1, 2]
        for fn in SORTING_ALGORITHMS.values():
            fn(arr)
            self.assertEqual(arr, [3, 1, 2])

    def test_merge_sort_is_stable(self):
        pairs = [(1, "a"), (0, "b"), (1, "c"), (0, "d"), (1, "e")]
        self.assertEqual(merge_sort(pairs, key=lambda x: x[0]),
                         [(0, "b"), (0, "d"), (1, "a"), (1, "c"), (1, "e")])

    def test_parcel_order(self):
        ps = generate_parcels(200, 20, seed=3)
        for name, fn in SORTING_ALGORITHMS.items():
            with self.subTest(algorithm=name):
                self.assertEqual(fn(ps, key=parcel_priority_key),
                                 sorted(ps, key=parcel_priority_key))
        out = merge_sort(ps, key=parcel_priority_key)
        for a, b in zip(out, out[1:]):
            self.assertLessEqual(a.deadline, b.deadline)
            if a.deadline == b.deadline:
                self.assertGreaterEqual(a.priority, b.priority)


class TestKnapsack(unittest.TestCase):
    def test_textbook_example(self):
        items = [Parcel(f"P{i}", "C1", w, 1, 24) for i, w in enumerate([1, 3, 4, 5])]
        values = {"P0": 1, "P1": 4, "P2": 5, "P3": 7}
        res = knapsack_01(items, 7, value=lambda p: values[p.pid])
        self.assertEqual(res.best_value, 9)          # items of weight 3 + 4
        self.assertEqual({p.pid for p in res.chosen}, {"P1", "P2"})

    def test_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(60):
            n = rng.randint(0, 12)
            w = [rng.randint(1, 15) for _ in range(n)]
            v = [rng.randint(1, 50) for _ in range(n)]
            cap = rng.randint(0, 40)
            items = list(range(n))
            res = knapsack_01(items, cap, weight=lambda i: w[i], value=lambda i: v[i])
            best, _ = knapsack_brute_force(w, v, cap)
            self.assertEqual(res.best_value, best)
            self.assertEqual(knapsack_value_only(w, v, cap), best)
            # chosen set is feasible and really has that value
            self.assertLessEqual(sum(w[i] for i in res.chosen), cap)
            self.assertEqual(sum(v[i] for i in res.chosen), best)

    def test_greedy_can_be_suboptimal(self):
        items = [Parcel("A", "C1", 10, 1, 24), Parcel("B", "C1", 20, 1, 24),
                 Parcel("C", "C1", 30, 1, 24)]
        vals = {"A": 60, "B": 100, "C": 120}
        dp = knapsack_01(items, 50, value=lambda p: vals[p.pid]).best_value
        greedy, _ = knapsack_greedy_ratio(items, 50, value=lambda p: vals[p.pid])
        self.assertEqual(dp, 220)
        self.assertEqual(greedy, 160)

    def test_zero_capacity(self):
        res = knapsack_01([Parcel("A", "C1", 1, 5, 2)], 0)
        self.assertEqual(res.best_value, 0)
        self.assertEqual(res.chosen, [])


class TestGraph(unittest.TestCase):
    def setUp(self):
        self.small = Graph.from_csv(os.path.join(DATA, "small_edges.csv"))

    def test_known_distances(self):
        dist, prev = dijkstra(self.small, "D")
        self.assertEqual(dist["C6"], 10.0)            # via C3 (3+7) beats direct 12
        self.assertEqual(reconstruct_path(prev, "D", "C6"), ["D", "C3", "C6"])
        self.assertEqual(dist["C8"], 13.0)
        self.assertEqual(dist["D"], 0.0)

    def test_matches_floyd_warshall(self):
        for seed in range(3):
            g = Graph.from_edges(generate_city(40, seed=seed))
            fw = floyd_warshall(g)
            for src in ["D", "C5", "C17"]:
                dist, prev = dijkstra(g, src)
                for v in g.nodes:
                    self.assertAlmostEqual(dist[v], fw[src][v], places=6)
                    path = reconstruct_path(prev, src, v)
                    length = sum(next(w for x, w in g.neighbors(a) if x == b)
                                 for a, b in zip(path, path[1:]))
                    self.assertAlmostEqual(length, dist[v], places=6)

    def test_unreachable(self):
        g = Graph.from_edges([("A", "B", 1)])
        g.add_node("Z")
        dist, prev = dijkstra(g, "A")
        self.assertEqual(dist["Z"], math.inf)
        self.assertEqual(reconstruct_path(prev, "A", "Z"), [])

    def test_negative_weight_rejected(self):
        with self.assertRaises(ValueError):
            Graph.from_edges([("A", "B", -1)])


class TestTSP(unittest.TestCase):
    def test_tours_are_valid_and_bounded(self):
        g = Graph.from_edges(generate_city(60, seed=5))
        rng = random.Random(5)
        for _ in range(10):
            stops = rng.sample([n for n in g.nodes if n != "D"], rng.randint(1, 8))
            pts = ["D"] + stops
            dm, prevs = build_distance_matrix(g, pts)
            nn = nearest_neighbor_tour("D", pts, dm)
            opt_tour = two_opt(nn, dm)
            exact, exact_tour = held_karp("D", pts, dm)
            for tour in (nn, opt_tour, exact_tour):
                self.assertEqual(tour[0], "D")
                self.assertEqual(tour[-1], "D")
                self.assertEqual(sorted(tour[1:-1]), sorted(stops))
            self.assertAlmostEqual(tour_length(exact_tour, dm), exact, places=6)
            self.assertLessEqual(tour_length(opt_tour, dm), tour_length(nn, dm) + 1e-9)
            self.assertGreaterEqual(tour_length(opt_tour, dm), exact - 1e-9)
            # expanded road path has the same length as the tour
            full = expand_tour(opt_tour, prevs)
            road = sum(next(w for x, w in g.neighbors(a) if x == b) for a, b in zip(full, full[1:]))
            self.assertAlmostEqual(road, tour_length(opt_tour, dm), places=6)


class TestPlanner(unittest.TestCase):
    def _check(self, parcels, graph, cfg):
        res = plan_deliveries(parcels, graph, cfg)
        delivered = [p.pid for t in res.trips for p in t.parcels]
        self.assertEqual(len(delivered), len(set(delivered)))           # no duplicates
        self.assertEqual(set(delivered) | {p.pid for p in res.unassigned},
                         {p.pid for p in parcels})                        # nothing lost
        for t in res.trips:
            self.assertLessEqual(t.total_weight, cfg.capacity_kg)
            self.assertEqual(t.total_weight, sum(p.weight for p in t.parcels))
            visited = set(t.stop_order)
            self.assertTrue({p.destination for p in t.parcels} <= visited)
        return res

    def test_small_dataset(self):
        parcels = load_parcels(os.path.join(DATA, "small_parcels.csv"))
        g = Graph.from_csv(os.path.join(DATA, "small_edges.csv"))
        res = self._check(parcels, g, PlanConfig(capacity_kg=40))
        self.assertEqual(len(res.trips), 3)
        self.assertEqual(res.trips[0].total_value, 391)
        self.assertEqual(res.trips[0].route_km, 35.0)
        self.assertEqual(res.late, [])

    def test_generated_datasets_and_options(self):
        for name, cap in (("medium", 60), ("large", 120)):
            parcels = load_parcels(os.path.join(DATA, f"{name}_parcels.csv"))
            g = Graph.from_csv(os.path.join(DATA, f"{name}_edges.csv"))
            for cfg in (PlanConfig(capacity_kg=cap),
                        PlanConfig(capacity_kg=cap, vehicles=3, window_factor=2)):
                with self.subTest(dataset=name, vehicles=cfg.vehicles):
                    self._check(parcels, g, cfg)

    def test_overweight_parcel_unassigned(self):
        g = Graph.from_edges([("D", "C1", 1)])
        ps = [Parcel("BIG", "C1", 99, 5, 2), Parcel("OK", "C1", 5, 1, 24)]
        res = self._check(ps, g, PlanConfig(capacity_kg=10))
        self.assertEqual([p.pid for p in res.unassigned], ["BIG"])

    def test_path_cache_gives_identical_plan(self):
        parcels = load_parcels(os.path.join(DATA, "medium_parcels.csv"))
        g = Graph.from_csv(os.path.join(DATA, "medium_edges.csv"))
        a = plan_deliveries(parcels, g, PlanConfig(capacity_kg=60, cache_paths=True))
        b = plan_deliveries(parcels, g, PlanConfig(capacity_kg=60, cache_paths=False))
        self.assertEqual([t.full_path for t in a.trips], [t.full_path for t in b.trips])
        self.assertEqual([t.route_km for t in a.trips], [t.route_km for t in b.trips])

    def test_candidate_window(self):
        ps = [Parcel(f"P{i}", "C1", 10, 1, i) for i in range(10)]
        self.assertEqual(len(candidate_window(ps, 20, 2)), 4)
        self.assertEqual(len(candidate_window(ps, 20, 0)), 10)

    def test_more_vans_never_increase_lateness_on_medium(self):
        parcels = load_parcels(os.path.join(DATA, "medium_parcels.csv"))
        g = Graph.from_csv(os.path.join(DATA, "medium_edges.csv"))
        late = [len(plan_deliveries(parcels, g, PlanConfig(capacity_kg=60, vehicles=v)).late)
                for v in (1, 2, 3)]
        self.assertEqual(late, sorted(late, reverse=True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
