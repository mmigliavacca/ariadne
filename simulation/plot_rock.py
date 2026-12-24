"""Charts of the rock model: loss against roughness, and relays against roughness.

Usage: python3 simulation/plot_rock.py PLACEMENT_JSON OUTPUT_DIR
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, MUTED, GRID, BAND = "#191919", "#666666", "#e6e6e6", "#f1f1ee"
SIZE_CM = (3, 5, 7.5, 10, 12.5, 15)


def tidy(axis):
    axis.grid(axis="y", color=GRID, linewidth=0.8)
    axis.set_axisbelow(True)
    axis.tick_params(length=0, labelcolor=MUTED)
    for side in axis.spines.values():
        side.set_visible(False)


def loss(target):
    with open("simulation/rock_loss.json") as file:
        tables = [t for t in json.load(file)["tables"] if t["section_m"] == [1.5, 2.0]]
    figure, axis = plt.subplots(figsize=(7.5, 4.4), layout="constrained")
    for table, color, name in zip(tables, (BLUE, AQUA, ORANGE), ("869.5 MHz", "1.9 GHz", "2.4 GHz")):
        h, y = 100 * np.array(table["roughness_m"]), np.array(table["loss_db_per_100m"])
        shown = h <= 20
        axis.plot(h[shown], y[shown], color=color, linewidth=2, label=name)
        axis.annotate(name, (h[shown][-1], y[shown][-1]), xytext=(6, 0), textcoords="offset points", va="center", color=INK)
    axis.set_xlim(0, 22.5)
    axis.set_ylim(0, 95)
    axis.set_xlabel("Roughness of the walls, RMS, cm", color=MUTED)
    axis.set_title("Loss in dB every 100 m, rock tunnel 1.5 m x 2.0 m, vertical antennas", loc="left", color=INK, fontsize=11)
    axis.legend(frameon=False, loc="upper left")
    tidy(axis)
    figure.savefig(target, dpi=160, metadata={"Software": None})


def relays(rows, target):
    figure, axes = plt.subplots(1, 3, figsize=(10, 4.2), sharey=True, layout="constrained")
    for axis, (candidate, name) in zip(axes, (("A FSK + 2.4 GHz", "869.5 MHz + 2.4 GHz"), ("D LoRa 2.4 GHz", "2.4 GHz alone"),
                                              ("C DECT NR+ 1.9 GHz", "DECT NR+ 1.9 GHz"))):
        found = [[r["relays"] for r in rows if r["scenario"] == f"rock {h:g} cm" and r["candidate"] == candidate] for h in SIZE_CM]
        middle, high = np.median(found, axis=1), np.percentile(found, 90, axis=1)
        axis.fill_between(SIZE_CM, middle, high, color=BLUE, alpha=0.2, linewidth=0)
        axis.plot(SIZE_CM, middle, color=BLUE, linewidth=2)
        axis.plot(SIZE_CM, high, color=BLUE, linewidth=1)
        axis.axhline(75, color=INK, linewidth=1, linestyle=(0, (4, 3)))
        axis.set_title(name, loc="left", color=INK, fontsize=11)
        axis.set_xticks(SIZE_CM, [f"{h:g}" for h in SIZE_CM])
        tidy(axis)
    axes[0].set_ylim(0, 260)
    axes[0].text(3, 79, "limit of 75", color=INK, fontsize=9)
    axes[0].annotate("90 % of the tunnels", (SIZE_CM[-3], high_at(rows, 10)), xytext=(-6, 14), textcoords="offset points",
                     ha="right", color=INK, fontsize=9)
    axes[0].set_ylabel("Relays needed for 10 km", color=MUTED)
    axes[1].set_xlabel("Roughness of the walls, RMS, cm. Thick line: median tunnel. Thin line: enough for 90 % of the tunnels", color=MUTED)
    figure.savefig(target, dpi=160, metadata={"Software": None})


def high_at(rows, size_cm):
    return np.percentile([r["relays"] for r in rows if r["scenario"] == f"rock {size_cm} cm" and r["candidate"] == "A FSK + 2.4 GHz"], 90)


if __name__ == "__main__":
    with open(sys.argv[1]) as source:
        results = json.load(source)["results"]
    folder = Path(sys.argv[2])
    loss(folder / "rock-loss.png")
    relays(results, folder / "rock-relays.png")
