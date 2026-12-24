"""Roughness of the rock that explains the loss measured in four mines, and the loss it gives in a small tunnel.

Usage: python3 simulation/rock.py simulation/rock.json OUTPUT_DIR
       python3 simulation/rock.py simulation/rock.json simulation/rock_loss.json --table
The second command writes the table read by the mesh simulator.
The loss of a tunnel is the sum of two slabs: side walls, and floor with ceiling.
"""

import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

from record import run_record  # noqa: E402
from rough_slab import antenna_gain_db, rough_loss_db_per_m  # noqa: E402


def slabs(section_m, polarisation):
    """(size in m, field crosses the walls) of the side walls and of floor with ceiling."""
    return (section_m[0], polarisation == "horizontal"), (section_m[1], polarisation == "vertical")


def cell(job):
    mhz, size_m, crossing, roughness_m, correlation_m, seeds, rock = job
    values = rough_loss_db_per_m(mhz * 1e6, size_m, crossing, roughness_m, correlation_m, range(seeds), **rock)[1]
    return [100 * float(v) for v in values]


STEEPEST = 1.6  # the grid goes a little beyond the steepest walls used, to have points to interpolate


def rms_slope(roughness_m, correlation_m):
    return 2**0.5 * roughness_m / correlation_m


def tables(cfg, pool):
    """Loss in dB per 100 m on the grid of roughness and correlation, for every slab needed."""
    needed = {(float(mhz), *slab) for site in cfg["sites"].values() for mhz in site["measured_db_per_100m"]
              for p in ("vertical", "horizontal") for slab in slabs(site["section_m"], p)}
    needed |= {(float(mhz), *slab) for mhz in cfg["target"]["frequencies_mhz"] for p in ("vertical", "horizontal")
               for slab in slabs(cfg["target"]["section_m"], p)}
    jobs = [(*key, h, c, cfg["table_seeds"], cfg["rock"])
            for key in sorted(needed, key=lambda k: -k[0] * k[1])  # longest first
            for h in cfg["roughness_m"] for c in cfg["correlation_m"] if rms_slope(h, c) <= STEEPEST]
    values = pool.map(cell, jobs, chunksize=1)
    result = {key: np.full((len(cfg["roughness_m"]), len(cfg["correlation_m"])), np.nan) for key in needed}
    for job, value in zip(jobs, values):
        result[job[:3]][cfg["roughness_m"].index(job[3]), cfg["correlation_m"].index(job[4])] = np.mean(value)
    return result, list(zip(jobs, values))


FINE = 25


def finer(cfg, table):
    """The table on a finer grid: linear in the square of the roughness and in the log of the correlation."""
    h = np.array(cfg["roughness_m"])
    fine_h = np.linspace(h[0], h[-1], 4 * FINE + 1)
    fine_c = np.geomspace(cfg["correlation_m"][0], cfg["correlation_m"][-1], FINE)
    rows = np.array([np.interp(fine_h**2, h**2, column) for column in table.T])
    return fine_h, fine_c, np.array([np.interp(np.log(fine_c), np.log(cfg["correlation_m"]), r) for r in rows.T])


def tunnel_loss(fine, section_m, mhz, polarisation):
    return sum(fine[(float(mhz), *slab)] for slab in slabs(section_m, polarisation))


def errors_db(cfg, fine, site, bands):
    """10 log10(model / measured) of one site on the fine grid: (band and polarisation, roughness, correlation)."""
    return np.array([10 * np.log10(tunnel_loss(fine, site["section_m"], mhz, p) / site["measured_db_per_100m"][mhz][i])
                     for mhz in bands for i, p in enumerate(("vertical", "horizontal"))])


def table_row(job):
    cfg, section_m, mhz, h = job
    table = cfg["mesh_table"]
    correlation_m = table["correlation_m"]
    loss, gains = 0, {}
    for axis, (size_m, crossing) in enumerate(slabs(section_m, "vertical")):
        loss += 100 * rough_loss_db_per_m(mhz * 1e6, size_m, crossing, h, correlation_m, range(table["seeds"]),
                                          **cfg["rock"])[0]
        places = {name: d for name, (wall, d) in table["antennas"].items() if wall == axis}
        gain = antenna_gain_db(mhz * 1e6, size_m, crossing, h, correlation_m, list(places.values()), **cfg["rock"])
        gains |= dict(zip(places, gain.tolist()))
    return loss, gains


def mesh_table(cfg, path):
    table = cfg["mesh_table"]
    jobs = [(cfg, s, mhz, h) for s in table["sections_m"] for mhz in table["frequencies_mhz"]
            for h in table["roughness_m"]]
    record = run_record(cfg["run_id"])
    with Pool() as pool:
        rows = pool.map(table_row, jobs, chunksize=1)
    count, result = len(table["roughness_m"]), []
    for i in range(0, len(jobs), count):
        result.append({"section_m": jobs[i][1], "frequency_mhz": jobs[i][2], "roughness_m": table["roughness_m"],
                       "loss_db_per_100m": [round(r[0], 2) for r in rows[i:i + count]],
                       "antenna_gain_db": {n: [round(r[1][n], 2) for r in rows[i:i + count]] for n in table["antennas"]}})
        print(result[-1], flush=True)
    with open(path, "w") as file:
        json.dump({**record, "correlation_m": table["correlation_m"], "tables": result}, file, indent=1)


def main(path, output, *options):
    with open(path) as file:
        cfg = json.load(file)
    if options == ("--table",):
        return mesh_table(cfg, output)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    record = run_record(cfg["run_id"])
    print(json.dumps(record))
    with Pool() as pool:
        table, raw = tables(cfg, pool)
    with open(output / "tables.json", "w") as file:
        json.dump({**record, "columns": "MHz, size m, field crosses walls, roughness m, correlation m | dB/100 m of each seed",
                   "results": [[*job[:5], value] for job, value in raw]}, file)
    grids = {key: finer(cfg, value) for key, value in table.items()}
    fine_h, fine_c, _ = next(iter(grids.values()))
    fine = {key: value[2] for key, value in grids.items()}
    too_steep = rms_slope(fine_h[:, None], fine_c[None, :]) > cfg["max_rms_slope"]
    sites = list(cfg["sites"].values())
    for grid in fine.values():
        grid[too_steep] = np.nan  # not checked with openEMS
    errors = np.array([errors_db(cfg, fine, s, cfg["fit_mhz"]) for s in sites])
    low = np.array([errors_db(cfg, fine, s, ["455"]) for s in sites])
    cost = (errors**2).mean(1)
    cost[:, too_steep] = np.inf
    def best(c):
        return np.unravel_index(np.nanargmin(c), c.shape)
    def show(e):
        return " ".join(f"{10 ** (v / 10):5.2f}" for v in e)
    print("\nroughness fitted on each site alone | model / measured: 915 V H, 2450 V H | 455 V H, not fitted")
    for name, c, e, l in zip(cfg["sites"], cost, errors, low):
        i, j = best(c)
        print(f"{name:24} RMS {100 * fine_h[i]:4.1f} cm, correlation {fine_c[j]:.2f} m | RMS error {np.sqrt(c[i, j]):.2f} dB | "
              f"{show(e[:, i, j])} | {show(l[:, i, j])}")
    i, j = best(cost.mean(0))
    print(f"all sites: RMS {100 * fine_h[i]:.1f} cm, correlation {fine_c[j]:.2f} m, error {np.sqrt(cost.mean(0)[i, j]):.2f} dB")
    print("each site predicted from the other three | model / measured")
    left_out = []
    for n, name in enumerate(cfg["sites"]):
        i, j = best(np.delete(cost, n, 0).mean(0))
        left_out.append(errors[n, :, i, j])
        print(f"{name:24} RMS {100 * fine_h[i]:4.1f} cm, correlation {fine_c[j]:.2f} m | {show(left_out[-1])}")
    left_out = np.array(left_out)
    print("RMS error left out: 915 MHz %.2f dB, 2450 MHz %.2f dB, correlation between bands %.2f" % (
        np.sqrt((left_out[:, :2] ** 2).mean()), np.sqrt((left_out[:, 2:] ** 2).mean()),
        np.corrcoef(left_out[:, :2].ravel(), left_out[:, 2:].ravel())[0, 1]))
    print("\ntarget", cfg["target"]["section_m"], "m, dB per 100 m, vertical (horizontal)")
    print("RMS cm, correlation m:", *cfg["target"]["frequencies_mhz"], "MHz")
    for h in (0, 0.03, 0.05, 0.075, 0.1, 0.125, 0.15, 0.2):
        for c in (0.3, 0.6, 1.2):
            i, j = np.abs(fine_h - h).argmin(), np.abs(np.log(fine_c / c)).argmin()
            print(f"{100 * h:5.1f} {c:4.1f}:", "  ".join(
                f"{tunnel_loss(fine, cfg['target']['section_m'], mhz, 'vertical')[i, j]:5.1f} "
                f"({tunnel_loss(fine, cfg['target']['section_m'], mhz, 'horizontal')[i, j]:5.1f})"
                for mhz in cfg["target"]["frequencies_mhz"]))


if __name__ == "__main__":
    main(*sys.argv[1:])
