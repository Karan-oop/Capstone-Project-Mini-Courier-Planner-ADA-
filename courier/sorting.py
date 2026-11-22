"""
Phase 2a - Package prioritisation (sorting).

Four comparison sorts are implemented from scratch so they can be compared:

    Algorithm       Best        Average     Worst       Extra space  Stable
    insertion_sort  O(n)        O(n^2)      O(n^2)      O(1)         yes
    merge_sort      O(n log n)  O(n log n)  O(n log n)  O(n)         yes
    quick_sort      O(n log n)  O(n log n)  O(n^2)      O(log n)     no
    heap_sort       O(n log n)  O(n log n)  O(n log n)  O(1)         no

Merge sort is the algorithm the planner uses: it is guaranteed O(n log n)
and it is STABLE, so parcels with an equal sort key keep their input order
(important for a fair, reproducible dispatch list).

Every function takes a `key` callable (like Python's sorted) and returns a
NEW list; the input list is never modified.
"""

import random
from typing import Callable, List, Sequence, TypeVar

T = TypeVar("T")
KeyFn = Callable[[T], object]


def parcel_priority_key(parcel):
    """Sort key for parcels: earliest deadline first, then highest priority,
    then lighter parcel, then parcel id (deterministic tie-break)."""
    return (parcel.deadline, -parcel.priority, parcel.weight, parcel.pid)


# --------------------------------------------------------------------------
# Insertion sort
# --------------------------------------------------------------------------
def insertion_sort(items: Sequence[T], key: KeyFn = lambda x: x) -> List[T]:
    arr = list(items)
    keys = [key(x) for x in arr]          # compute each key once
    for i in range(1, len(arr)):
        cur_item, cur_key = arr[i], keys[i]
        j = i - 1
        # shift larger elements one position to the right
        while j >= 0 and keys[j] > cur_key:
            arr[j + 1], keys[j + 1] = arr[j], keys[j]
            j -= 1
        arr[j + 1], keys[j + 1] = cur_item, cur_key
    return arr


# --------------------------------------------------------------------------
# Merge sort (used by the planner)
# --------------------------------------------------------------------------
def merge_sort(items: Sequence[T], key: KeyFn = lambda x: x) -> List[T]:
    decorated = [(key(x), x) for x in items]
    return [x for _, x in _merge_sort(decorated)]


def _merge_sort(arr):
    if len(arr) <= 1:
        return arr
    mid = len(arr) // 2
    left = _merge_sort(arr[:mid])
    right = _merge_sort(arr[mid:])
    return _merge(left, right)


def _merge(left, right):
    merged = []
    i = j = 0
    while i < len(left) and j < len(right):
        # "<=" keeps the sort stable: on ties the LEFT element goes first
        if left[i][0] <= right[j][0]:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


# --------------------------------------------------------------------------
# Quick sort (randomised pivot, three-way partition)
# --------------------------------------------------------------------------
def quick_sort(items: Sequence[T], key: KeyFn = lambda x: x,
               rng: random.Random = None) -> List[T]:
    rng = rng or random.Random(0)
    decorated = [(key(x), x) for x in items]
    _quick_sort(decorated, 0, len(decorated) - 1, rng)
    return [x for _, x in decorated]


def _quick_sort(arr, lo, hi, rng):
    # Loop on the larger part, recurse on the smaller one -> O(log n) stack.
    while lo < hi:
        pivot = arr[rng.randint(lo, hi)][0]
        # Dutch-national-flag partition: < pivot | == pivot | > pivot
        lt, i, gt = lo, lo, hi
        while i <= gt:
            k = arr[i][0]
            if k < pivot:
                arr[lt], arr[i] = arr[i], arr[lt]
                lt += 1
                i += 1
            elif k > pivot:
                arr[i], arr[gt] = arr[gt], arr[i]
                gt -= 1
            else:
                i += 1
        if (lt - lo) < (hi - gt):
            _quick_sort(arr, lo, lt - 1, rng)
            lo = gt + 1
        else:
            _quick_sort(arr, gt + 1, hi, rng)
            hi = lt - 1


# --------------------------------------------------------------------------
# Heap sort
# --------------------------------------------------------------------------
def heap_sort(items: Sequence[T], key: KeyFn = lambda x: x) -> List[T]:
    arr = [(key(x), x) for x in items]
    n = len(arr)

    def sift_down(root, end):
        while True:
            child = 2 * root + 1
            if child > end:
                return
            if child + 1 <= end and arr[child + 1][0] > arr[child][0]:
                child += 1
            if arr[root][0] < arr[child][0]:
                arr[root], arr[child] = arr[child], arr[root]
                root = child
            else:
                return

    # build a max-heap, then repeatedly move the max to the end
    for start in range(n // 2 - 1, -1, -1):
        sift_down(start, n - 1)
    for end in range(n - 1, 0, -1):
        arr[0], arr[end] = arr[end], arr[0]
        sift_down(0, end - 1)
    return [x for _, x in arr]


SORTING_ALGORITHMS = {
    "insertion_sort": insertion_sort,
    "merge_sort": merge_sort,
    "quick_sort": quick_sort,
    "heap_sort": heap_sort,
}
