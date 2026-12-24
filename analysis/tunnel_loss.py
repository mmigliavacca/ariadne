"""Loss of a straight rectangular tunnel seen as a waveguide with lossy walls.

Lowest mode only, after Emslie, Lagace and Strong (1975). Valid far from the
antennas and when the wavelength is much shorter than the tunnel's width.
Usage: python3 analysis/tunnel_loss.py analysis/band_comparison.json
"""

import json
import math
import sys

SPEED_OF_LIGHT_M_S = 299_792_458.0
DB_PER_NEPER_POWER = 10 / math.log(10)
FREE_SPACE_IMPEDANCE_OHM = 376.73
DIPOLE_RESISTANCE_OHM = 73.0


def wavelength_m(frequency_hz):
    return SPEED_OF_LIGHT_M_S / frequency_hz


def wall_loss_db_per_m(frequency_hz, width_m, height_m, rel_permittivity, polarisation):
    """Loss from the power that leaks into flat walls."""
    root = math.sqrt(rel_permittivity - 1)
    across = rel_permittivity / root  # walls crossed by the electric field
    along = 1 / root
    side, floor = (along, across) if polarisation == "vertical" else (across, along)
    return DB_PER_NEPER_POWER * wavelength_m(frequency_hz) ** 2 * (
        side / width_m**3 + floor / height_m**3
    )


def roughness_loss_db_per_m(frequency_hz, width_m, height_m, roughness_rms_m):
    return DB_PER_NEPER_POWER * math.pi**2 * roughness_rms_m**2 * wavelength_m(frequency_hz) * (
        1 / width_m**4 + 1 / height_m**4
    )


def tilt_loss_db_per_m(frequency_hz, tilt_rms_deg):
    return DB_PER_NEPER_POWER * math.pi**2 * math.radians(tilt_rms_deg) ** 2 / wavelength_m(frequency_hz)


def antenna_loss_db(frequency_hz, width_m, height_m):
    """Power that one centred half-wave dipole fails to couple into the lowest mode."""
    coupling = FREE_SPACE_IMPEDANCE_OHM * wavelength_m(frequency_hz) ** 2 / (
        math.pi**2 * DIPOLE_RESISTANCE_OHM * width_m * height_m
    )
    return -10 * math.log10(coupling)


def slope_db_per_m(frequency_hz, width_m, height_m, rel_permittivity, polarisation, walls):
    return (
        wall_loss_db_per_m(frequency_hz, width_m, height_m, rel_permittivity, polarisation)
        + roughness_loss_db_per_m(frequency_hz, width_m, height_m, walls["roughness_rms_m"])
        + tilt_loss_db_per_m(frequency_hz, walls["tilt_rms_deg"])
    )


def main(path):
    with open(path) as file:
        cfg = json.load(file)
    tunnel = cfg["tunnel"]
    eps = tunnel["rel_permittivity"]
    size = (tunnel["width_m"], tunnel["height_m"])
    print("run", cfg["run_id"])

    print("\nvalidation, dB per 100 m (vertical, horizontal)")
    for site in cfg["validation"]:
        for mhz, measured in site["measured_db_per_100m"].items():
            model = [
                100 * slope_db_per_m(float(mhz) * 1e6, site["width_m"], site["height_m"], eps, pol,
                                     cfg["walls"][site["walls"]])
                for pol in ("vertical", "horizontal")
            ]
            print(f"{site['site']:16} {mhz:>5} MHz  model {model[0]:6.1f} {model[1]:6.1f}"
                  f"  measured {measured[0]:6.1f} {measured[1]:6.1f}")

    (low_name, low), (high_name, high) = cfg["bands"].items()
    antennas = {n: 2 * antenna_loss_db(b["frequency_hz"], *size) for n, b in cfg["bands"].items()}
    print("\nloss at the two antennas, dB:", {n: round(v, 1) for n, v in antennas.items()})
    antenna_gap = antennas[high_name] - antennas[low_name]
    power_gap = low["max_eirp_dbm"] - high["max_eirp_dbm"]
    corner_gap = high["corner_loss_db"] - low["corner_loss_db"]
    for wall_name, walls in cfg["walls"].items():
        for pol in ("vertical", "horizontal"):
            slopes = {n: slope_db_per_m(b["frequency_hz"], *size, eps, pol, walls)
                      for n, b in cfg["bands"].items()}
            gain = slopes[low_name] - slopes[high_name]
            print(f"\n{wall_name}, {pol}:", {n: f"{100 * v:.1f} dB/100 m" for n, v in slopes.items()})
            print("  equal at, m: same power %.0f, legal power %.0f, legal power and one corner %.0f" % (
                antenna_gap / gain, (antenna_gap + power_gap) / gain,
                (antenna_gap + power_gap + corner_gap) / gain))
            for d in cfg["distances_m"]:
                print(f"  {d:5} m", {n: f"{antennas[n] + slopes[n] * d:.0f} dB" for n in slopes})


if __name__ == "__main__":
    main(sys.argv[1])
