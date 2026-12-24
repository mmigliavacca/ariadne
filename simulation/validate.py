"""Compare the tunnel model with a second calculation and with published measurements.

Usage: python3 simulation/validate.py simulation/validation.json
"""

import json
import sys

import numpy as np

from propagation import DB_PER_NEPER_POWER, SPEED_OF_LIGHT_M_S, Tunnel, body_loss_db, ray_loss_db

POLARISATIONS = "vertical", "horizontal"
DIPOLE_GAIN_DBI = 2.15


def concrete(cfg):
    print("\nconcrete tunnel, dB per 100 m, model / measured, vertical then horizontal")
    for mhz, measured in cfg["measured_db_per_100m"].items():
        model = [100 * Tunnel(float(mhz) * 1e6, *cfg["section_m"], polarisation=p).slope_db_per_m()
                 for p in POLARISATIONS]
        print(f"{mhz:>5} MHz", "  ".join(f"{a:6.1f} / {b:6.1f}" for a, b in zip(model, measured)))


def rock_errors_db(cfg):
    """Error in the slope, as 10 log10(model / measured), for each site, value, size factor and tilt."""
    errors = np.zeros((len(cfg["rock"]), 4, len(cfg["size_factors"]), len(cfg["tilts_deg"])))
    tilts = np.pi**2 * np.radians(cfg["tilts_deg"]) ** 2 * DB_PER_NEPER_POWER
    for i, site in enumerate(cfg["rock"].values()):
        cases = [(mhz, k) for mhz in cfg["rock_fit_mhz"] for k in (0, 1)]
        for j, (mhz, k) in enumerate(cases):
            for a, factor in enumerate(cfg["size_factors"]):
                tunnel = Tunnel(float(mhz) * 1e6, *site["section_m"], size_factor=factor, polarisation=POLARISATIONS[k])
                slope = 100 * (tunnel.slope_db_per_m() + tilts / tunnel.wavelength_m)
                errors[i, j, a] = 10 * np.log10(slope / site["measured_db_per_100m"][mhz][k])
    return errors


def best_fit(errors_db, sites):
    cost = (errors_db[sites] ** 2).mean((0, 1))
    return np.unravel_index(cost.argmin(), cost.shape)


def rock(cfg):
    errors = rock_errors_db(cfg)
    sites = list(cfg["rock"])
    a, b = best_fit(errors, range(len(sites)))
    print(f"\nrock, fitted on all sites: size factor {cfg['size_factors'][a]}, tilt {cfg['tilts_deg'][b]} deg, "
          f"RMS error {np.sqrt((errors[:, :, a, b] ** 2).mean()):.2f} dB")
    print("model / measured when the site is left out of the fit: 915 MHz V, H, 2450 MHz V, H")
    left_out = []
    for i, site in enumerate(sites):
        a, b = best_fit(errors, [j for j in range(len(sites)) if j != i])
        left_out.append(errors[i, :, a, b])
        print(f"{site:24}", " ".join(f"{10 ** (e / 10):5.2f}" for e in left_out[-1]))
    low, high = np.array(left_out)[:, :2], np.array(left_out)[:, 2:]
    print(f"RMS error left out: 915 MHz {np.sqrt((low**2).mean()):.2f} dB, 2450 MHz {np.sqrt((high**2).mean()):.2f} dB, "
          f"correlation {np.corrcoef(low.ravel(), high.ravel())[0, 1]:.2f}")


def rays(cfg):
    print("\nmodes minus image rays, dB, averaged over +-15 % of the distance, at", cfg["distances_m"], "m")
    for mhz in cfg["frequencies_mhz"]:
        tunnel = Tunnel(mhz * 1e6, *cfg["section_m"])
        for name, xy in cfg["positions_m"].items():
            differences = []
            for distance in cfg["distances_m"]:
                z = np.linspace(0.85, 1.15, 40) * distance
                gap = tunnel.loss_db(z, xy, xy) - ray_loss_db(mhz * 1e6, *cfg["section_m"], z, xy, xy)
                differences.append(10 * np.log10(np.mean(10 ** (gap / 10))))
            print(f"{mhz:>7} MHz {name:7}", " ".join(f"{d:6.1f}" for d in differences))


def strip_loss_db(frequency_hz, width_m, to_tx_m, to_rx_m):
    """Free-space loss behind a tall strip, by the Fresnel integral. The same idea as the screen in the tunnel."""
    edge = width_m / 2 * np.sqrt(2 * (to_tx_m + to_rx_m) * frequency_hz / SPEED_OF_LIGHT_M_S / (to_tx_m * to_rx_m))
    v = np.linspace(-edge, edge, 4001)
    blocked = np.exp(-1j * np.pi * v**2 / 2).sum() * (v[1] - v[0])
    return -20 * np.log10(np.abs(1 - blocked / (1 - 1j)))


def bodies(cfg, walls):
    print("\npeople in the tunnel, extra loss in dB: 10 %, median, 90 % of the draws")
    rng = np.random.default_rng(cfg["seed"])
    centre = np.array(cfg["section_m"]) / 2
    for mhz in cfg["frequencies_mhz"]:
        tunnel = Tunnel(mhz * 1e6, *cfg["section_m"], **walls)
        for name, places in cfg["groups_m"].items():
            loss = body_loss_db(tunnel, cfg["link_m"], centre, centre, [(p, cfg["width_m"]) for p in places],
                                rng, cfg["draws"])
            print(f"{mhz:>7} MHz {name:9}", " ".join(f"{x:5.1f}" for x in np.percentile(loss, [10, 50, 90])))
    f = cfg["indoor_frequency_mhz"] * 1e6
    print("free space, one person halfway, antennas at",
          ", ".join(f"{d} m: {strip_loss_db(f, cfg['width_m'], d, d):.1f} dB" for d in cfg["indoor_distances_m"]),
          "(measured indoors at 2.4 GHz: median 10 dB)")


def reach_m(tunnel, xy, budget_db, distances_m=np.arange(5.0, 3000, 5)):
    ok = tunnel.loss_db(distances_m, xy, xy) <= budget_db
    return distances_m[ok][-1] if ok.any() else 0


def nickel_mine(cfg, walls):
    print("\nnickel mine, 2.4 GHz, reach in m (measured:", cfg["measured_m"], "). The section is not published")
    budget = cfg["power_dbm"] + 2 * DIPOLE_GAIN_DBI - cfg["device_loss_db"] - cfg["threshold_dbm"]
    for width_m, height_m in cfg["section_m"]:
        tunnel = Tunnel(cfg["frequency_mhz"] * 1e6, width_m, height_m, **walls)
        places = {"centre": (width_m / 2, height_m / 2), "wall": (0.1, 1.5), "floor": (width_m / 2, 0.1)}
        print(f"{width_m} m x {height_m} m", {n: int(reach_m(tunnel, xy, budget)) for n, xy in places.items()})


def cave(cfg, walls):
    print("\ncave rescue relays, 868 MHz LoRa SF11, reach in m (measured: 40 m to 120 m)")
    budget = cfg["power_dbm"] + 2 * DIPOLE_GAIN_DBI - cfg["device_loss_db"] - cfg["sensitivity_dbm"] - cfg["margin_db"]
    z = np.arange(5.0, 1000, 5)
    for section in cfg["sections_m"]:
        tunnel = Tunnel(cfg["frequency_mhz"] * 1e6, *section, **walls)
        xy = (section[0] / 2, 0.3)
        for every in cfg["corner_every_m"]:
            loss = tunnel.loss_db(z, xy, xy) + cfg["corner_loss_db"] * (z // every)
            ok = z[loss <= budget]
            print(f"{section[0]} m x {section[1]} m, a corner every {every} m: {ok[-1] if len(ok) else 0:.0f} m, "
                  f"slope {100 * tunnel.slope_db_per_m():.0f} dB/100 m")


def main(path, simulation_path="simulation/mesh.json"):
    with open(path) as file:
        cfg = json.load(file)
    with open(simulation_path) as file:
        rock_walls = json.load(file)["walls"]["rock"]
    walls = {"size_factor": rock_walls["size_factor"], "tilt_deg": rock_walls["tilt_deg"]}
    print("run", cfg["run_id"], "validation")
    concrete(cfg["concrete"])
    rock(cfg)
    rays(cfg["ray_check"])
    bodies(cfg["body"], walls)
    nickel_mine(cfg["nickel_mine"], walls)
    cave(cfg["cave"], walls)


if __name__ == "__main__":
    main(*sys.argv[1:])
