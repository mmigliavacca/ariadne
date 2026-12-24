"""Loss at a 90 degree junction for vertical antennas, by full-wave simulation (openEMS) seen from above.

The field is parallel to the side walls and uniform in height, so floor and ceiling are left out.
Usage: python3 simulation/corner.py MHZ MAIN_WIDTH_M SIDE_WIDTH_M
"""

import sys
import tempfile

import h5py
import numpy as np
from CSXCAD import ContinuousStructure
from openEMS import openEMS

from propagation import DB_PER_NEPER_POWER, SPEED_OF_LIGHT_M_S, across, complex_permittivity

PEC, PML = 0, 3
MARGIN_M = 0.2


def smooth_modes(frequency_hz, width_m, eps):
    """Order and loss (Np/m of power) of the waves between two flat walls, field parallel to them."""
    k = 2 * np.pi * frequency_hz / SPEED_OF_LIGHT_M_S
    orders = np.arange(1, int(0.95 * k * width_m / np.pi) + 1)
    return orders, 2 * np.abs(np.sqrt(k**2 - across(width_m, orders, k, eps, False)[0] ** 2 + 0j).imag)


def corner_loss_db(centre_hz, main_m, side_m, after_m=(10, 30, 100), rel_permittivity=8.9, conductivity_s_m=0.15,
                   before_m=3.0, arm_m=4.0, cells_per_rock_wavelength=8, threads=4):
    """Loss added by the turn when the receiver is after_m beyond it. The main tunnel goes on past the junction."""
    f = centre_hz * np.linspace(0.95, 1.05, 9)
    cell = SPEED_OF_LIGHT_M_S / f.max() / np.sqrt(rel_permittivity) / cells_per_rock_wavelength
    fdtd = openEMS(EndCriteria=1e-4, NrTS=10**7)
    fdtd.SetGaussExcite(centre_hz, 0.12 * centre_hz)
    fdtd.SetBoundaryCond([PML, PML, PEC, PEC, PML, PML])
    csx = ContinuousStructure()
    fdtd.SetCSX(csx)
    grid = csx.GetGrid()
    grid.SetDeltaUnit(1)
    junction = before_m + side_m / 2
    low, high = np.array([-main_m / 2 - MARGIN_M, 0.0]), np.array([main_m / 2 + arm_m, junction + side_m / 2 + 1.0])
    x, z = (np.linspace(a, b, int((b - a) / cell) + 1) for a, b in zip(low, high))
    for name, values in zip("xyz", (x, np.array([-1, 0, 1]) * cell, z)):
        grid.AddLine(name, values)
    rock = csx.AddMaterial("rock", epsilon=rel_permittivity, kappa=conductivity_s_m)
    rock.AddBox([x[0], -cell, z[0]], [x[-1], cell, z[-1]], priority=1)
    air = csx.AddMaterial("air", epsilon=1)
    air.AddBox([-main_m / 2, -cell, z[0]], [main_m / 2, cell, z[-1]], priority=2)
    air.AddBox([0, -cell, junction - side_m / 2], [x[-1], cell, junction + side_m / 2], priority=2)
    source = csx.AddExcitation("source", 0, [0, 1, 0])
    source.SetWeightFunction(["0", f"cos({np.pi / main_m}*x)", "0"])
    source.AddBox([-main_m / 2, -cell, z[12]], [main_m / 2, cell, z[12]], priority=5)
    every = max(1, int(0.1 * SPEED_OF_LIGHT_M_S / f.max() / cell))
    dump = csx.AddDump("field", dump_type=10, dump_mode=1, file_type=1, frequency=list(f), sub_sampling=[every, 1, every])
    dump.AddBox([x[0], -cell, z[12]], [x[-10], cell, z[-10]])
    with tempfile.TemporaryDirectory() as folder:
        fdtd.Run(folder + "/run", numThreads=threads, verbose=0)
        with h5py.File(folder + "/run/field.h5") as file:
            x, z = file["/Mesh/x"][:].astype(float), file["/Mesh/z"][:].astype(float)
            field = np.array([file[f"/FieldData/FD/f{i}"][1, :, 1, :] for i in range(len(f))])  # frequency, x, z
    eps = complex_permittivity(f[:, None], rel_permittivity, conductivity_s_m)

    def split(position, values, start, width):
        """Power in each mode of a cross-section."""
        inside = (position > start) & (position < start + width)
        orders = np.arange(1, int(0.95 * 2 * width * centre_hz / SPEED_OF_LIGHT_M_S) + 1)
        waves = np.sin(np.outer(orders, np.pi * (position[inside] - start) / width))
        amplitude = 2 / width * (waves @ values[inside]) * (position[1] - position[0])
        return np.abs(amplitude) ** 2 * width / 2

    losses = []
    for i, frequency in enumerate(f):
        _, main_loss = smooth_modes(frequency, main_m, eps[i, 0])
        orders, side_loss = smooth_modes(frequency, side_m, eps[i, 0])
        planes = np.flatnonzero((z > 1.0) & (z < before_m - 0.5))
        arriving = np.mean([split(x, field[i][:, j], -main_m / 2, main_m)[0]
                            * np.exp(-main_loss[0] * (before_m - z[j])) for j in planes])
        count = min(len(orders), int(0.95 * 2 * side_m * centre_hz / SPEED_OF_LIGHT_M_S))
        planes = np.flatnonzero((x > main_m / 2 + 2.0) & (x < main_m / 2 + arm_m - 0.5))
        entering = np.mean([split(z, field[i][j], junction - side_m / 2, side_m)[:count]
                            * np.exp(side_loss[:count] * (x[j] - main_m / 2)) for j in planes], axis=0)
        losses.append([arriving / np.sum(entering * np.exp(-(side_loss[:count] - side_loss[0]) * d)) for d in after_m]
                      + [arriving / entering[0]])
    return 10 * np.log10(1 / np.mean(1 / np.array(losses), axis=0))


if __name__ == "__main__":
    mhz, main_width_m, side_width_m = map(float, sys.argv[1:])
    print("CORNER", mhz, main_width_m, side_width_m, "loss dB after 10 m, 30 m, 100 m, lowest mode only:",
          corner_loss_db(mhz * 1e6, main_width_m, side_width_m).round(1))
