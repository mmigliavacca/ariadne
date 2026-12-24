"""Full-wave simulation (openEMS, finite differences in time) of a tunnel section with rough walls.

Needs openEMS, see docs/resources/simulation-tools.md. Two kinds of section:
  slab: two facing walls only, uniform in the other direction. Cheap, reaches 2.4 GHz.
  full: four walls. Heavy, used at 869.5 MHz.
The wave starts as the lowest mode of the smooth tunnel and travels along z.
"""

import tempfile
from pathlib import Path

import h5py
import numpy as np
from CSXCAD import ContinuousStructure
from openEMS import openEMS

from propagation import SPEED_OF_LIGHT_M_S
from walls import correlated, fade_in

PEC, PMC, PML = 0, 1, 3
VOXELS_PER_BLOCK = 60


class Section:
    """Rectangular section with rough walls. size_m[1] is None for a slab. Lengths in metres."""

    def __init__(self, size_m, length_m, frequency_hz, roughness_m, correlation_m, seed, polarisation,
                 rel_permittivity=8.9, conductivity_s_m=0.15, cells_per_rock_wavelength=10, rough_start_m=1.5,
                 across_walls=True):
        self.size_m, self.length_m, self.polarisation = size_m, length_m, polarisation
        self.eps, self.sigma = rel_permittivity, conductivity_s_m
        self.f = np.atleast_1d(frequency_hz).astype(float)
        self.cell_m = SPEED_OF_LIGHT_M_S / self.f.max() / np.sqrt(rel_permittivity) / cells_per_rock_wavelength
        rng = np.random.default_rng([seed, 7])
        self.voxel_m = max(self.cell_m, min(correlation_m / 6, 2.5 * self.cell_m)) if roughness_m else 0.1
        self.z_m = np.arange(0, length_m + 2 * self.voxel_m, self.voxel_m)
        envelope = roughness_m * fade_in(self.z_m, rough_start_m)
        self.is_slab = size_m[1] is None
        self.half_m = [s / 2 for s in size_m if s is not None]
        reach = 3.2 * roughness_m + 0.2 if roughness_m else 0.2
        self.outer_m = [h + reach for h in self.half_m]
        self.walls = []  # for each dimension, displacement of the low and high wall outwards
        for axis in range(1 if self.is_slab else 2):
            if self.is_slab or not across_walls:
                pair = [correlated(rng, (len(self.z_m),), self.voxel_m, correlation_m)[:, None] for _ in range(2)]
            else:
                self.t_m = np.arange(-self.outer_m[1 - axis], self.outer_m[1 - axis] + self.voxel_m, self.voxel_m)
                pair = [correlated(rng, (len(self.z_m), len(self.t_m)), self.voxel_m, correlation_m)
                        for _ in range(2)]
            self.walls.append([np.clip(w, -3, 3) * envelope[:, None] for w in pair])

    def rock(self, x_m, y_m):
        """True where there is rock, for every voxel (z, y, x)."""
        def outside(axis, along, transverse):
            low, high = self.walls[axis]
            if low.shape[1] > 1:
                column = np.clip(np.round((transverse + self.outer_m[1 - axis]) / self.voxel_m).astype(int),
                                 0, low.shape[1] - 1)
                low, high = low[:, column], high[:, column]
            half = self.half_m[axis]
            return (along < -half - low[:, :, None]) | (along > half + high[:, :, None])
        result = outside(0, x_m[None, None, :], y_m)
        if not self.is_slab:
            result = result | outside(1, y_m[None, None, :], x_m).transpose(0, 2, 1)
        return np.broadcast_to(result, (len(self.z_m), len(y_m), len(x_m)))

    def write_voxels(self, folder, csx, edges):
        """Rock as voxel files, in blocks along z because openEMS searches each block from its start."""
        x = np.arange(-self.outer_m[0], self.outer_m[0] + self.voxel_m, self.voxel_m / (3 if self.is_slab else 1))
        y = np.array([0.0]) if self.is_slab else np.arange(-self.outer_m[1], self.outer_m[1] + self.voxel_m, self.voxel_m)
        rock = self.rock(x[:-1] + np.diff(x) / 2, y if self.is_slab else y[:-1] + np.diff(y) / 2)
        y_edges = np.array([-1.0, 1.0]) if self.is_slab else y
        for i, start in enumerate(range(0, len(self.z_m) - 1, VOXELS_PER_BLOCK)):
            z = self.z_m[start:start + VOXELS_PER_BLOCK + 1]
            name = str(folder / f"rock{i}.h5")
            with h5py.File(name, "w") as file:
                file.attrs["Version"] = 2.0  # without it openEMS leaves out the rock, with only a warning
                for key, value in (("/mesh/x", x), ("/mesh/y", y_edges), ("/mesh/z", z)):
                    file[key] = value.astype(np.float32)
                file["/DiscData"] = rock[start:start + len(z) - 1].astype(np.uint8)
                file["/DiscData"].attrs["DB_Size"] = np.int32(2)
                file["/DiscData"].attrs["epsR"] = np.array([1, self.eps], np.float32)
                file["/DiscData"].attrs["kappa"] = np.array([0, self.sigma], np.float32)
            material = csx.AddDiscMaterial(f"rock{i}", filename=name, filetype=0, scale=1, use_db_background=True)
            material.AddBox([edges[0][0], edges[1][0], z[0]], [edges[0][-1], edges[1][-1], z[-1]], priority=1)

    def run(self, threads=1, every_m=0.1, verbose=0):
        """Power (relative) in the air at each distance, and in the lowest mode. Shapes (frequency, distance)."""
        f0, bandwidth = self.f.mean(), max(np.ptp(self.f), 0.1 * self.f.mean())
        cell, absorber = self.cell_m, 8 * self.cell_m
        fdtd = openEMS(EndCriteria=1e-4, NrTS=10**7)
        fdtd.SetGaussExcite(f0, bandwidth)
        side = {"parallel": PEC, "crossing": PMC}[self.polarisation] if self.is_slab else PML
        fdtd.SetBoundaryCond([PML, PML, side, side, PML, PML])
        csx = ContinuousStructure()
        fdtd.SetCSX(csx)
        grid = csx.GetGrid()
        grid.SetDeltaUnit(1)
        def lines(low, high):
            return np.linspace(low, high, int(np.ceil((high - low) / cell)) + 1)
        x = lines(-self.outer_m[0] - absorber, self.outer_m[0] + absorber)
        y = np.array([-1, 0, 1]) * cell if self.is_slab else lines(-self.outer_m[1] - absorber, self.outer_m[1] + absorber)
        z = lines(0, self.length_m)
        for name, values in zip("xyz", (x, y, z)):
            grid.AddLine(name, values)
        # Slab along x. "parallel": field along y, parallel to the walls. "crossing": along x, across them.
        direction = [0, 1, 0] if not self.is_slab or self.polarisation == "parallel" else [1, 0, 0]
        weight = f"cos({np.pi / (2 * self.half_m[0])}*x)"
        if not self.is_slab:
            weight += f"*cos({np.pi / (2 * self.half_m[1])}*y)"
        source = csx.AddExcitation("source", 0, direction)
        source.SetWeightFunction([weight if d else "0" for d in direction])
        ends = [[-h, h] for h in self.half_m] + ([[y[0], y[-1]]] if self.is_slab else [])
        source_z = z[12]
        source.AddBox([ends[0][0], ends[1][0], source_z], [ends[0][1], ends[1][1], source_z], priority=5)
        sampling = [max(1, int(0.12 * SPEED_OF_LIGHT_M_S / self.f.max() / cell))] * 2 + [max(1, round(every_m / cell))]
        if self.is_slab:
            sampling[1] = 1
        dump = csx.AddDump("field", dump_type=10, dump_mode=1, file_type=1, frequency=list(self.f), sub_sampling=sampling)
        dump.AddBox([-self.outer_m[0], y[0] if self.is_slab else -self.outer_m[1], z[12]],
                    [self.outer_m[0], y[-1] if self.is_slab else self.outer_m[1], z[-10]])
        with tempfile.TemporaryDirectory() as folder:
            self.write_voxels(Path(folder), csx, (x, y))
            fdtd.Run(folder + "/run", numThreads=threads, verbose=verbose)
            return self.read(Path(folder) / "run" / "field.h5", direction.index(1), source_z)

    def read(self, name, component, source_z):
        with h5py.File(name) as file:
            x, y, z = (file[f"/Mesh/{n}"][:].astype(float) for n in "xyz")
            fields = np.array([file[f"/FieldData/FD/f{i}"][component] for i in range(len(self.f))])
        lowest = np.cos(np.pi * x / (2 * self.half_m[0])) * (np.abs(x) < self.half_m[0])
        if self.is_slab:
            fields = fields[:, :, len(y) // 2, :]
            air = np.abs(fields) ** 2 * (~self.rock_at(x, z))[None]
            return {"z_m": z - source_z, "x_m": x, "power": air.sum(1),
                    "lowest": np.abs(np.einsum("fxz,x->fz", fields, lowest)) ** 2 / (lowest**2).sum(),
                    "profile": air}
        other = np.cos(np.pi * y / (2 * self.half_m[1])) * (np.abs(y) < self.half_m[1])
        inside = (np.abs(x) < self.outer_m[0])[:, None] & (np.abs(y) < self.outer_m[1])[None, :]
        mask = ~self.rock(x, y)[np.clip(np.round(z / self.voxel_m).astype(int), 0, len(self.z_m) - 1)]
        air = np.abs(fields) ** 2 * (mask.transpose(2, 1, 0) & inside[:, :, None])[None]
        return {"z_m": z - source_z, "x_m": x, "y_m": y, "power": air.sum((1, 2)),
                "lowest": np.abs(np.einsum("fxyz,x,y->fz", fields, lowest, other)) ** 2
                          / (lowest**2).sum() / (other**2).sum(), "profile": air}

    def rock_at(self, x, z):
        return self.rock(x, np.array([0.0]))[np.clip(np.round(z / self.voxel_m).astype(int), 0, len(self.z_m) - 1), 0].T


def slope_db_per_100m(z_m, power, start_m):
    """Straight-line fit of the level in dB beyond start_m, one value for each frequency."""
    far = z_m >= start_m
    return -100 * np.polyfit(z_m[far], 10 * np.log10(power[:, far]).T, 1)[0]
