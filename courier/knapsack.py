"""
Phase 2b - Box filling with 0/1 Knapsack (Dynamic Programming).

Problem: the van can carry at most `capacity` kg. Each parcel i has an
integer weight w_i and a value v_i. Choose a subset with total weight
<= capacity and maximum total value. A parcel is either taken or not (0/1).

Recurrence (dp[i][c] = best value using the first i parcels, capacity c):

    dp[0][c] = 0
    dp[i][c] = dp[i-1][c]                                  if w_i > c
             = max(dp[i-1][c], dp[i-1][c - w_i] + v_i)     otherwise

Answer = dp[n][capacity]. The chosen parcels are recovered by walking the
table backwards: if dp[i][c] != dp[i-1][c] then parcel i was taken.

Time  O(n * W)   Space O(n * W) for the full table (needed for backtracking)
`knapsack_value_only` shows the O(W) space optimisation (value only).
"""

from dataclasses import dataclass
from itertools import combinations
from typing import Callable, List, Sequence, Tuple


@dataclass
class KnapsackResult:
    best_value: int
    chosen: list
    total_weight: int
    table: List[List[int]]


def knapsack_01(items: Sequence, capacity: int,
                weight: Callable = lambda p: p.weight,
                value: Callable = lambda p: p.value) -> KnapsackResult:
    if capacity < 0:
        raise ValueError("capacity must be non-negative")
    n = len(items)
    w = [int(weight(x)) for x in items]
    v = [int(value(x)) for x in items]

    dp = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        wi, vi = w[i - 1], v[i - 1]
        prev, row = dp[i - 1], dp[i]
        for c in range(capacity + 1):
            best = prev[c]                       # skip parcel i
            if wi <= c and prev[c - wi] + vi > best:
                best = prev[c - wi] + vi         # take parcel i
            row[c] = best

    # Backtrack to find which parcels were taken.
    chosen_idx = []
    c = capacity
    for i in range(n, 0, -1):
        if dp[i][c] != dp[i - 1][c]:
            chosen_idx.append(i - 1)
            c -= w[i - 1]
    chosen_idx.reverse()                      # keep the (sorted) input order
    chosen = [items[i] for i in chosen_idx]
    return KnapsackResult(
        best_value=dp[n][capacity],
        chosen=chosen,
        total_weight=sum(w[i] for i in chosen_idx),
        table=dp,
    )


def knapsack_value_only(weights: Sequence[int], values: Sequence[int],
                        capacity: int) -> int:
    """Space-optimised DP: one row of size W+1, iterate capacity downwards
    so each item is used at most once. O(n*W) time, O(W) space."""
    dp = [0] * (capacity + 1)
    for wi, vi in zip(weights, values):
        for c in range(capacity, wi - 1, -1):
            if dp[c - wi] + vi > dp[c]:
                dp[c] = dp[c - wi] + vi
    return dp[capacity]


def knapsack_brute_force(weights: Sequence[int], values: Sequence[int],
                         capacity: int) -> Tuple[int, tuple]:
    """Try all 2^n subsets. Only for verifying the DP on small inputs."""
    n = len(weights)
    best, best_set = 0, ()
    for r in range(n + 1):
        for subset in combinations(range(n), r):
            wt = sum(weights[i] for i in subset)
            if wt <= capacity:
                val = sum(values[i] for i in subset)
                if val > best:
                    best, best_set = val, subset
    return best, best_set


def knapsack_greedy_ratio(items: Sequence, capacity: int,
                          weight: Callable = lambda p: p.weight,
                          value: Callable = lambda p: p.value) -> Tuple[int, list]:
    """Greedy by value/weight ratio - fast O(n log n) heuristic, NOT optimal
    for 0/1 knapsack. Used only to show why DP is needed."""
    order = sorted(items, key=lambda x: value(x) / max(weight(x), 1), reverse=True)
    total_w = total_v = 0
    chosen = []
    for x in order:
        if total_w + weight(x) <= capacity:
            chosen.append(x)
            total_w += weight(x)
            total_v += value(x)
    return total_v, chosen


def format_dp_table(result: KnapsackResult, items: Sequence, max_cols: int = 16,
                    capacity_step: int = 1) -> str:
    """Pretty-print (part of) the DP table as evidence for the report."""
    table = result.table
    capacity = len(table[0]) - 1
    cols = list(range(0, capacity + 1, capacity_step))
    if len(cols) > max_cols:
        step = max(1, capacity // (max_cols - 1))
        cols = list(range(0, capacity + 1, step))
        if cols[-1] != capacity:
            cols.append(capacity)
    head = "item(w,v)".ljust(16) + "".join(f"{c:>6}" for c in cols)
    lines = ["DP table  dp[i][c]  (rows = parcels in sorted order, cols = capacity kg)",
             head, "-" * len(head)]
    lines.append("0: none".ljust(16) + "".join(f"{table[0][c]:>6}" for c in cols))
    for i, it in enumerate(items, start=1):
        label = f"{i}:{it.pid}({it.weight},{it.value})"
        lines.append(label.ljust(16) + "".join(f"{table[i][c]:>6}" for c in cols))
    return "\n".join(lines)
