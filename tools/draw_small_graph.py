"""Draw the small city graph and the planned routes (results/small_graph_routes.png)."""

import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from courier.graph import Graph  # noqa: E402
from courier.io_utils import load_parcels  # noqa: E402
from courier.planner import PlanConfig, plan_deliveries  # noqa: E402

# hand-chosen layout positions (for drawing only; distances come from the CSV)
POS = {"D": (0, 0), "C1": (-2, 2), "C2": (1, 2.2), "C3": (1.8, -0.6), "C4": (-1, 4.4),
       "C5": (1.6, 4.4), "C6": (4.2, 0.2), "C7": (4.2, 3.6), "C8": (6, 1.6)}
C = ["#2a78d6", "#eb6834", "#1baf7a"]
SURFACE, GRID, MUTED, TEXT = "#fcfcfb", "#c9c8c2", "#52514e", "#0b0b0b"


def main():
    g = Graph.from_csv(os.path.join(ROOT, "data", "small_edges.csv"))
    parcels = load_parcels(os.path.join(ROOT, "data", "small_parcels.csv"))
    res = plan_deliveries(parcels, g, PlanConfig(capacity_kg=40))

    fig, axes = plt.subplots(1, len(res.trips), figsize=(5 * len(res.trips), 4.6))
    fig.patch.set_facecolor(SURFACE)
    for ax, trip, col in zip(axes, res.trips, C):
        ax.set_facecolor(SURFACE)
        ax.set_axis_off()
        drawn = set()
        for u in g.nodes:
            for v, w in g.neighbors(u):
                if (v, u) in drawn:
                    continue
                drawn.add((u, v))
                (x1, y1), (x2, y2) = POS[u], POS[v]
                ax.plot([x1, x2], [y1, y2], color=GRID, linewidth=1.2, zorder=1)
                ax.text((x1 + x2) / 2, (y1 + y2) / 2, f"{w:g}", fontsize=8, color=MUTED,
                        ha="center", va="center", zorder=2,
                        bbox=dict(boxstyle="round,pad=0.15", fc=SURFACE, ec="none"))
        path = trip.full_path
        for a, b in zip(path, path[1:]):
            ax.annotate("", xy=POS[b], xytext=POS[a], zorder=3,
                        arrowprops=dict(arrowstyle="-|>", color=col, lw=2,
                                        shrinkA=11, shrinkB=11, mutation_scale=12))
        stops = {s.node for s in trip.stops}
        for n, (x, y) in POS.items():
            fc = TEXT if n == "D" else (col if n in stops else SURFACE)
            ec = TEXT if n == "D" else (SURFACE if n in stops else MUTED)
            ax.scatter([x], [y], s=380, color=fc, edgecolors=ec, linewidths=2, zorder=4)
            ax.text(x, y, n, color=SURFACE if (n == "D" or n in stops) else TEXT,
                    fontsize=8, ha="center", va="center", fontweight="bold", zorder=5)
        ax.set_title(f"Trip {trip.number}: {trip.route_km:g} km, {trip.total_weight} kg\n"
                     + " → ".join(trip.stop_order), fontsize=9, color=TEXT)
    fig.suptitle("Small city graph (edge labels = km) and planned trips "
                 "(filled = stop on this trip)", fontsize=11, color=TEXT)
    fig.tight_layout()
    out = os.path.join(ROOT, "results", "small_graph_routes.png")
    fig.savefig(out, dpi=150, facecolor=SURFACE)
    print("  ->", os.path.relpath(out, ROOT))


if __name__ == "__main__":
    main()
