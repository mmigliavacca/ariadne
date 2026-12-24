"""Compare the rock model with the loss measured in two narrow caves. Nothing is fitted here.

Usage: python3 simulation/cave.py simulation/cave.json OUTPUT_DIR
"""

import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

from propagation import Tunnel  # noqa: E402
from record import run_record  # noqa: E402
from rock import slabs  # noqa: E402
from rough_slab import rough_loss_db_per_m  # noqa: E402


def slope_db_per_m(distance_m, loss_db, start_m):
    """Slope of a straight-line fit beyond start_m, and its standard error."""
    far = np.array(distance_m) >= start_m
    fit, covariance = np.polyfit(np.array(distance_m)[far], np.array(loss_db)[far], 1, cov=True)
    return float(fit[0]), float(covariance[0, 0] ** 0.5)


def rough_slope(job):
    mhz, section_m, roughness_m, correlation_m, seeds, rock = job
    return sum(rough_loss_db_per_m(mhz * 1e6, size, crossing, roughness_m, correlation_m, range(seeds), **rock)[0]
               for size, crossing in slabs(section_m, "vertical"))


def level_change_db(curve, before_m, after_m):
    """Mean loss over the second range of distances, less the mean over the first."""
    distance, loss = np.array(curve["distance_m"]), np.array(curve["loss_db"])
    first, second = (loss[(distance >= a) & (distance <= b)].mean() for a, b in (before_m, after_m))
    return second - first


def main(path, output):
    with open(path) as file:
        cfg = json.load(file)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    record = run_record(cfg["run_id"])
    print(json.dumps(record))
    cave, section, curves = cfg["straight_cave"], cfg["straight_cave"]["section_m"], cfg["straight_cave"]["measured"]
    jobs = [(float(mhz), section, h, c, cfg["seeds"], cfg["rock"]) for mhz in curves for h, c in cfg["walls"]]
    with Pool() as pool:
        rough = pool.map(rough_slope, jobs, chunksize=1)
    results = []
    print(f"\nslope in {cave['name']}, dB per metre")
    for i, (mhz, curve) in enumerate(curves.items()):
        measured, error = slope_db_per_m(curve["distance_m"], curve["loss_db"], cave["start_m"])
        smooth = Tunnel(float(mhz) * 1e6, *section, **cfg["rock"]).slope_db_per_m()
        first = Tunnel(float(mhz) * 1e6, *section, **cfg["rock"], **cfg["first_model"]).slope_db_per_m()
        values = rough[i * len(cfg["walls"]):(i + 1) * len(cfg["walls"])]
        print(f"{mhz:>7} MHz | measured {measured:.2f} +- {error:.2f} | smooth {smooth:.2f} | first rock model {first:.2f} | "
              + ", ".join(f"RMS {100 * h:.0f} cm corr {c} m: {v:.2f}" for (h, c), v in zip(cfg["walls"], values)))
        results.append({"frequency_mhz": float(mhz), "measured": measured, "measured_error": error, "smooth": smooth,
                        "first_model": first, "rough": values})
    print(f"\nchange of the mean loss across the bends of {cfg['bends']['name']}, dB, distance included")
    for mhz, curve in cfg["bends"]["measured"].items():
        print(f"{mhz:>7} MHz | " + ", ".join(f"{b['angle_deg']} deg at {b['at_m']} m: "
              f"{level_change_db(curve, b['before_m'], b['after_m']):.1f}" for b in cfg["bends"]["at"]))
    with open(output / "cave.json", "w") as file:
        json.dump({**record, "walls": cfg["walls"], "slopes_db_per_m": results}, file)


if __name__ == "__main__":
    main(*sys.argv[1:])
