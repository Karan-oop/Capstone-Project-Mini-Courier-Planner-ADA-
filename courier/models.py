"""
Data model for the Mini-Courier Planner.

A Parcel is the basic unit of work. Every parcel has:
    pid          unique parcel id, e.g. "P01"
    destination  id of the delivery point (a node in the city graph)
    weight       integer weight in kg (integer so that 0/1 knapsack DP works)
    priority     1 (low) .. 5 (critical)
    deadline     latest delivery time in hours after the van leaves the depot

The knapsack step needs a single "value" per parcel. We derive it from
priority and urgency, so that critical / urgent parcels are worth more.
"""

from dataclasses import dataclass, field
from typing import Dict, List

# Planning horizon (hours) used to turn a deadline into an urgency bonus.
HORIZON_HOURS = 24


@dataclass(frozen=True)
class Parcel:
    pid: str
    destination: str
    weight: int
    priority: int
    deadline: int

    @property
    def value(self) -> int:
        """Benefit of delivering this parcel on the current trip.

        value = 10 * priority + urgency bonus
        urgency bonus = hours left before the deadline expires inside the
        planning horizon (an earlier deadline gives a larger bonus).
        """
        urgency = max(0, HORIZON_HOURS - self.deadline)
        return 10 * self.priority + urgency


@dataclass
class Stop:
    """One delivery stop on a route, with its estimated arrival time."""
    node: str
    arrival_km: float
    arrival_hour: float
    parcels: List[Parcel] = field(default_factory=list)


@dataclass
class Trip:
    """Everything the planner decided for one vehicle trip."""
    number: int
    parcels: List[Parcel]
    total_weight: int
    total_value: int
    stop_order: List[str]          # depot -> stops -> depot (TSP tour)
    full_path: List[str]           # tour expanded into real graph nodes
    route_km: float
    start_hour: float
    stops: List[Stop]
    late_parcels: List[Parcel]
    timings: Dict[str, float]      # step name -> seconds
    nn_route_km: float = 0.0       # tour length before 2-opt improvement
    vehicle: int = 1               # which van drives this trip
