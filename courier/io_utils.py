"""Loading and saving datasets (CSV)."""

import csv
from typing import List, Sequence, Tuple

from .models import Parcel


def load_parcels(path: str) -> List[Parcel]:
    """CSV columns: parcel_id,destination,weight_kg,priority,deadline_hr"""
    parcels = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            p = Parcel(
                pid=row["parcel_id"].strip(),
                destination=row["destination"].strip(),
                weight=int(row["weight_kg"]),
                priority=int(row["priority"]),
                deadline=int(row["deadline_hr"]),
            )
            if p.weight <= 0:
                raise ValueError(f"{p.pid}: weight must be a positive integer")
            if not 1 <= p.priority <= 5:
                raise ValueError(f"{p.pid}: priority must be between 1 and 5")
            parcels.append(p)
    return parcels


def save_parcels(path: str, parcels: Sequence[Parcel]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["parcel_id", "destination", "weight_kg", "priority", "deadline_hr"])
        for p in parcels:
            w.writerow([p.pid, p.destination, p.weight, p.priority, p.deadline])


def save_edges(path: str, edges: Sequence[Tuple[str, str, float]]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["from", "to", "distance_km"])
        for u, v, d in edges:
            w.writerow([u, v, d])
