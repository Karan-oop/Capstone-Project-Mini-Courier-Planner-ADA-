"""
Render saved program output (results/*.txt) as terminal-style PNG images
for the report's screenshot section.

    python main.py --save results/trace_small.txt
    python -m unittest discover -s tests -v 2> results/test_report.txt
    python tools/render_screenshots.py
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
OUT = os.path.join(ROOT, "screenshots")
BG, FG, PROMPT = "#1a1a19", "#f0efec", "#3987e5"


def section(lines, start, end=None):
    """Lines from the banner containing `start` up to the banner with `end`."""
    i = next(k for k, l in enumerate(lines) if start in l) - 1
    j = len(lines)
    if end:
        j = next(k for k, l in enumerate(lines) if end in l and k > i + 1) - 1
    return lines[i:j]


def render(name, command, lines):
    lines = [l.rstrip("\n") for l in lines]
    width = max(len(l) for l in lines + [command]) + 4
    height = len(lines) + 3
    fig = plt.figure(figsize=(width * 0.075, height * 0.17), dpi=130)
    fig.patch.set_facecolor(BG)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.text(1, 1, "$ " + command, family="monospace", fontsize=9, color=PROMPT, va="center")
    for k, l in enumerate(lines):
        ax.text(1, k + 2.2, l, family="monospace", fontsize=9, color=FG, va="center")
    path = os.path.join(OUT, name)
    fig.savefig(path, facecolor=BG)
    plt.close(fig)
    print("  ->", os.path.relpath(path, ROOT))


def main():
    os.makedirs(OUT, exist_ok=True)
    small = open(os.path.join(RES, "trace_small.txt"), encoding="utf-8").read().splitlines()
    cmd = "python main.py"
    render("01_input_and_graph.png", cmd, section(small, "MINI-COURIER PLANNER", "PHASE 2a"))
    render("02_sorting.png", cmd, section(small, "PHASE 2a", "PHASE 2b"))
    render("03_knapsack_dp.png", cmd, section(small, "PHASE 2b", "PHASE 3a"))
    render("04_dijkstra.png", cmd, section(small, "PHASE 3a", "PHASE 3b"))
    render("05_routes.png", cmd, section(small, "PHASE 3b", "SUMMARY"))
    render("06_summary_runtime.png", cmd, section(small, "SUMMARY"))

    large = open(os.path.join(RES, "trace_large.txt"), encoding="utf-8").read().splitlines()
    render("07_large_dataset_summary.png",
           "python main.py --dataset large --capacity 120 --vehicles 10 --brief",
           large[:12] + ["   ..."] + section(large, "SUMMARY"))

    tests = open(os.path.join(RES, "test_report.txt"), encoding="utf-8").read().splitlines()
    render("08_unit_tests.png", "python -m unittest discover -s tests -v", tests)


if __name__ == "__main__":
    main()
