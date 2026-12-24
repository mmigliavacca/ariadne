"""Relays needed on the 10 km route, for the main scenarios.

Usage: python3 simulation/plot.py PLACEMENT_JSON OUTPUT_PNG
"""

import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

CANDIDATES = {"A LoRa + 2.4 GHz": "A  869.5 MHz + 2.4 GHz", "B LoRa 869.5 MHz": "B  869.5 MHz",
              "C DECT NR+ 1.9 GHz": "C  DECT NR+ 1.9 GHz", "D LoRa 2.4 GHz": "D  2.4 GHz"}
SCENARIOS = {"concrete": "Smooth concrete", "reference": "Rough rock (reference)",
             "relays 0.3 m from the wall": "Rough rock, relays 0.3 m from the wall",
             "0.3 m from the wall, hears one relay": "Rough rock, 0.3 m from the wall, no spare relay"}
LIMIT, AXIS_MAX, CAP = 50, 210, 300
INK, MUTED, GRID, BLUE = "#191919", "#666666", "#e6e6e6", "#257de0"


def main(source, target):
    with open(source) as file:
        rows = json.load(file)["results"]
    figure, axes = plt.subplots(len(SCENARIOS), 1, figsize=(8, 8.4), sharex=True, layout="constrained")
    for axis, (scenario, title) in zip(axes, SCENARIOS.items()):
        for line, (candidate, label) in enumerate(CANDIDATES.items()):
            relays = [r["relays"] for r in rows if r["scenario"] == scenario and r["candidate"] == candidate]
            middle, high = np.median(relays), np.percentile(relays, 90)
            axis.plot([middle, min(high, AXIS_MAX)], [line, line], color=BLUE, linewidth=2, solid_capstyle="butt")
            axis.plot(middle, line, "o", color=BLUE, markersize=9, markeredgecolor="white", markeredgewidth=1.5)
            top = f"over {CAP}" if high >= CAP else f"{high:.0f}"
            text = f"{middle:.0f} to {top}"
            if high <= AXIS_MAX - 35:
                start = max(high + 3, LIMIT + 2) if high < LIMIT + 1 else high + 3  # clear of the limit line
                axis.text(start, line, text, va="center", color=INK, fontsize=9)
            else:
                axis.text(AXIS_MAX, line - 0.32, text + " →", va="center", ha="right", color=INK, fontsize=9)
        axis.axvline(LIMIT, color=INK, linewidth=1, linestyle=(0, (4, 3)))
        axis.set_yticks(range(len(CANDIDATES)), CANDIDATES.values(), color=INK, fontsize=9)
        axis.set_ylim(len(CANDIDATES) - 0.4, -0.7)
        axis.set_xlim(0, AXIS_MAX)
        axis.set_title(title, loc="left", color=INK, fontsize=10.5, fontweight="bold")
        axis.grid(axis="x", color=GRID, linewidth=0.8)
        axis.set_axisbelow(True)
        axis.tick_params(length=0, labelcolor=MUTED)
        axis.tick_params(axis="y", labelcolor=INK)
        for side in axis.spines.values():
            side.set_visible(False)
    axes[0].text(LIMIT + 2, -0.55, "limit of 50", color=INK, fontsize=9, va="center")
    axes[-1].set_xlabel("Relays needed for 10 km. Dot: median tunnel. End of the line: 90 % of tunnels need no more than this",
                        color=MUTED, fontsize=9)
    figure.savefig(target, dpi=160, metadata={"Software": None})


if __name__ == "__main__":
    main(*sys.argv[1:])
