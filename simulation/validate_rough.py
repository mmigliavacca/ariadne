"""Compare the fast model of rough walls with the full-wave simulation, on the same walls.

Usage: python3 simulation/validate_rough.py simulation/validate_rough.json OUTPUT_DIR
Needs openEMS, see docs/resources/simulation-tools.md.
"""

import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

from record import run_record  # noqa: E402
from rough_slab import Slab  # noqa: E402


def quiet():
    """openEMS and its libraries write directly to the terminal."""
    nowhere = os.open(os.devnull, os.O_WRONLY)
    os.dup2(nowhere, 1)
    os.dup2(nowhere, 2)


def fast_loss(section, axis, size_m, crossing, frequencies_hz, start_m, columns=7):
    from fullwave import slope_db_per_100m
    low, high = section.walls[axis]
    count = low.shape[1]
    chosen = np.linspace(0.2 * count, 0.8 * count - 1, columns).astype(int) if count > 1 else [0]
    spread_m = 3.2 * 2 * np.abs(np.array(section.walls[axis])).max() / 3 + 0.01
    levels = [Slab(f, size_m, crossing, spread_m).power_db(low[:, c], high[:, c], section.voxel_m)
              for f in frequencies_hz for c in chosen]
    return float(np.mean(slope_db_per_100m(section.z_m, 10 ** (np.array(levels) / 10), start_m)))


def compare(job):
    from fullwave import Section, slope_db_per_100m
    case, seed, threads = job
    quiet()
    began = time.time()
    f = case["frequency_mhz"] * 1e6 * np.array([0.96, 0.98, 1, 1.02, 1.04])
    complete = case["walls"] == "all"
    size = case["size_m"] if complete else (case["size_m"], None)
    section = Section(size, case["length_m"], f, case["roughness_m"], case["correlation_m"], seed, case["walls"],
                      cells_per_rock_wavelength=case["cells"])
    result = section.run(threads=threads)
    full_wave = float(slope_db_per_100m(result["z_m"], result["power"], case["start_m"]).mean())
    if complete:
        fast = sum(fast_loss(section, axis, size[axis], axis == 1, f[::2], case["start_m"]) for axis in (0, 1))
    else:
        fast = fast_loss(section, 0, size[0], case["walls"] == "crossing", f, case["start_m"])
    return {**case, "seed": seed, "full_wave_db_per_100m": full_wave, "fast_db_per_100m": fast,
            "seconds": round(time.time() - began)}


def main(path, output):
    with open(path) as file:
        cfg = json.load(file)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    record = run_record(cfg["run_id"])
    print(json.dumps(record))
    rows = []
    def show(row):
        rows.append(row)
        print(f"{row['frequency_mhz']:>6} MHz, {str(row['size_m']):>10} m, {row['walls']:8} RMS {100 * row['roughness_m']:4.1f} cm, "
              f"correlation {row['correlation_m']:.2f} m, seed {row['seed']}, {row['cells']} cells | openEMS "
              f"{row['full_wave_db_per_100m']:5.1f}, fast {row['fast_db_per_100m']:5.1f} dB/100 m | {row['seconds']} s", flush=True)
    small = [(c, s, 1) for c in cfg["cases"] if c["walls"] != "all" for s in range(c["seeds"])]
    with Pool(maxtasksperchild=1) as pool:
        for row in pool.imap(compare, small):
            show(row)
    for job in [(c, s, os.cpu_count()) for c in cfg["cases"] if c["walls"] == "all" for s in range(c["seeds"])]:
        with Pool(1) as pool:
            show(pool.apply(compare, (job,)))
    ratio = np.array([r["fast_db_per_100m"] / r["full_wave_db_per_100m"] for r in rows if r["roughness_m"]])
    print(f"fast / openEMS over {len(ratio)} rough cases: mean {ratio.mean():.2f}, from {ratio.min():.2f} to {ratio.max():.2f}")
    with open(output / "full-wave.json", "w") as file:
        json.dump({**record, "results": rows}, file)


if __name__ == "__main__":
    main(*sys.argv[1:])
