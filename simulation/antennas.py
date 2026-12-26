"""Two antennas side by side, one for each band: coupling between them, and change of the pattern.

Needs PyNEC, in its own environment (see docs/resources/simulation-tools.md).
Usage: python simulation/antennas.py simulation/antennas.json OUTPUT_DIR
"""

import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import PyNEC

from record import run_record

LIGHT_M_PER_S = 299_792_458
Z0_OHM = 50


def wire(start, end, segments, radius_mm):
    return [c / 1000 for c in start], [c / 1000 for c in end], segments, radius_mm / 1000


def odd(value):
    """At least 5, and odd, so that a dipole can be fed in the middle."""
    return max(5, 2 * round((value - 1) / 2) + 1)


def dipoles(cfg, spacing_mm):
    """Half-wave dipoles, lower ends at the same height. spacing None: one alone, for each band."""
    wires, feeds = [], []
    for mhz, x_mm in ((cfg["low_mhz"], 0), (cfg["high_mhz"], spacing_mm)):
        length = cfg["shortening"] * LIGHT_M_PER_S / mhz / 1e6 / 2 * 1000
        segments = odd(length / cfg["segment_mm"])
        wires.append(wire((x_mm, 0, 0), (x_mm, 0, length), segments, cfg["wire_radius_mm"]))
        feeds.append((len(wires), segments // 2 + 1))
    return wires, feeds


def board(cfg, spacing_mm):
    """Quarter-wave wires on a plate made of a grid, placed around its middle."""
    width, depth = cfg["plate_mm"]
    cell = cfg["plate_cell_mm"]
    start = width / 2 - round(spacing_mm / 2 / cell) * cell
    wires, feeds = [], []
    for mhz, x_mm in ((cfg["low_mhz"], start), (cfg["high_mhz"], start + spacing_mm)):
        length = cfg["shortening"] * LIGHT_M_PER_S / mhz / 1e6 / 4 * 1000
        wires.append(wire((x_mm, depth / 2, 0), (x_mm, depth / 2, length), odd(length / cfg["segment_mm"]),
                          cfg["wire_radius_mm"]))
        feeds.append((len(wires), 1))
    xs, ys = np.arange(0, width + cell, cell), np.arange(0, depth + cell, cell)
    for y in ys:
        wires += [wire((a, y, 0), (a + cell, y, 0), 1, cfg["plate_radius_mm"]) for a in xs[:-1]]
    for x in xs:
        wires += [wire((x, b, 0), (x, b + cell, 0), 1, cfg["plate_radius_mm"]) for b in ys[:-1]]
    return wires, feeds


def solve(wires, feed, mhz, load=None, pattern=False):
    """Drive one feed with 1 V. load: (feed, ohm) at the other antenna. No load is a short circuit."""
    nec = PyNEC.nec_context()
    geometry = nec.get_geometry()
    for tag, (start, end, segments, radius) in enumerate(wires, 1):
        geometry.wire(tag, segments, *start, *end, radius, 1, 1)
    nec.geometry_complete(0)
    if load:
        (tag, segment), ohm = load
        nec.ld_card(4, tag, segment, segment, float(np.real(ohm)), float(np.imag(ohm)), 0)
    nec.fr_card(0, 1, mhz, 0)
    nec.ex_card(0, *feed, 0, 1, 0, 0, 0, 0, 0)
    if pattern:
        nec.rp_card(0, 1, 72, 1, 0, 0, 0, 90, 0, 0, 5, 0, 0)  # horizontal plane, every 5 degrees
    else:
        nec.xq_card(0)
    return nec


def current(nec, feed):
    currents = nec.get_structure_currents(0)
    tags = np.asarray(currents.get_current_segment_tag())
    return np.asarray(currents.get_current())[np.flatnonzero(tags == feed[0])[feed[1] - 1]]


def admittances(wires, feeds, mhz):
    y = np.empty((2, 2), complex)
    for driven in (0, 1):
        nec = solve(wires, feeds[driven], mhz)
        y[:, driven] = [current(nec, f) for f in feeds]
    return y


def coupling_db(y):
    """Power into the other antenna's load over the power available: with 50 ohm, and with the best match."""
    s = np.linalg.solve(np.eye(2) + Z0_OHM * y, np.eye(2) - Z0_OHM * y)
    k = (2 * y[0, 0].real * y[1, 1].real - (y[0, 1] * y[1, 0]).real) / abs(y[0, 1] * y[1, 0])
    best = k - np.sqrt(max(k * k - 1, 0))
    return 20 * np.log10(abs(s[1, 0])), 10 * np.log10(best)


def horizontal_gain_dbi(wires, feeds, own, mhz, ohm=None):
    load = None if ohm is None else (feeds[1 - own], ohm)
    nec = solve(wires, feeds[own], mhz, load, pattern=True)
    return np.asarray(nec.get_radiation_pattern(0).get_gain()).ravel()


def pattern_change(cfg, build, spacing_mm, own):
    """Lowest and highest gain around the antenna, and the largest loss in one direction against the antenna alone."""
    mhz = (cfg["low_mhz"], cfg["high_mhz"])[own]
    wires, feeds = build(cfg, spacing_mm)
    without = [w for i, w in enumerate(wires) if i != 1 - own]
    alone = horizontal_gain_dbi(without, [(1, feeds[own][1])] * 2, 0, mhz)
    matched = horizontal_gain_dbi(wires, feeds, own, mhz, Z0_OHM)
    angles = np.pi * (np.arange(cfg["reactances"]) + 0.5) / cfg["reactances"] - np.pi / 2
    reactive = [horizontal_gain_dbi(wires, feeds, own, mhz, 1j * Z0_OHM * np.tan(a)) for a in angles]
    reactive.sort(key=lambda g: (alone - g).max())
    cases = {"alone": alone, "50 ohm": matched, "best reactance": reactive[0], "worst reactance": reactive[-1]}
    return {name: {"gain_dbi": [g.min(), g.max()], "largest_loss_db": (alone - g).max()} for name, g in cases.items()}


def study(job):
    cfg, shape, spacing_mm = job
    build = {"whips": dipoles, "board": board}[shape]
    wires, feeds = build(cfg, spacing_mm)
    row = {"shape": shape, "spacing_mm": spacing_mm}
    for own, name in enumerate(("low", "high")):
        with_50, best = coupling_db(admittances(wires, feeds, cfg[f"{name}_mhz"]))
        row[name] = {"coupling_50_ohm_db": with_50, "coupling_best_match_db": best,
                     "pattern": pattern_change(cfg, build, spacing_mm, own)}
    return row


def main():
    cfg = json.loads(Path(sys.argv[1]).read_text())
    output = Path(sys.argv[2])
    output.mkdir(parents=True, exist_ok=True)
    record = run_record(cfg["run_id"])
    print(json.dumps(record))
    with Pool() as pool:
        rows = pool.map(study, [(cfg, s, d) for s in ("whips", "board") for d in cfg["spacings_mm"]], chunksize=1)
    print("at the other receiver: dBm with 50 ohm / with the best possible match")
    print("largest loss in one direction, dB: other antenna in 50 ohm / best reactance / worst reactance")
    for row in rows:
        for name in ("low", "high"):
            r, power = row[name], cfg[f"{name}_power_dbm"]
            loss = [r["pattern"][k]["largest_loss_db"] for k in ("50 ohm", "best reactance", "worst reactance")]
            print(f"{row['shape']} {row['spacing_mm']:3} mm, sends {cfg[f'{name}_mhz']:6} MHz at {power} dBm: "
                  f"coupling {r['coupling_50_ohm_db']:6.1f} / {r['coupling_best_match_db']:6.1f} dB, at the other receiver "
                  f"{power + r['coupling_50_ohm_db']:6.1f} / {power + r['coupling_best_match_db']:6.1f} | largest loss "
                  + " / ".join(f"{v:5.1f}" for v in loss))
    (output / "antennas.json").write_text(json.dumps({**record, "config": cfg, "results": rows}))


if __name__ == "__main__":
    main()
