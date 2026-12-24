"""Sionna RT in a narrow tunnel: smooth straight section against image rays, and a 90 degree junction.

Usage: python3 simulation/ray_tracing.py straight | corner MHZ BOUNCES SAMPLES DISTANCE_TO_CORNER_M
Needs Sionna RT, see docs/resources/simulation-tools.md. In Sionna x runs along the tunnel, y across it, z up.
"""

import sys
import tempfile

import numpy as np
from sionna.rt import (PathSolver, PlanarArray, RadioMaterial, Receiver, SceneObject, Transmitter, load_scene)

from propagation import SPEED_OF_LIGHT_M_S, Tunnel, complex_permittivity, reflection

EPS, SIGMA = 8.9, 0.15


def scene(quads, frequency_hz, tx_m, rx_m):
    """Tunnel made of flat rectangles, with vertical isotropic antennas."""
    vertices, faces = {}, []
    for quad in quads:
        a, b, c, d = (vertices.setdefault(tuple(map(float, p)), len(vertices)) for p in quad)
        faces += [(a, b, c), (a, c, d)]
    with tempfile.NamedTemporaryFile("w", suffix=".ply", delete=False) as file:
        file.write(f"ply\nformat ascii 1.0\nelement vertex {len(vertices)}\nproperty float x\nproperty float y\n"
                   f"property float z\nelement face {len(faces)}\nproperty list uchar int vertex_indices\nend_header\n")
        file.writelines("%g %g %g\n" % v for v in vertices)
        file.writelines("3 %d %d %d\n" % f for f in faces)
    result = load_scene()
    result.frequency = frequency_hz
    rock = RadioMaterial("rock", relative_permittivity=EPS, conductivity=SIGMA, thickness=1.0)
    result.edit(add=[SceneObject(fname=file.name, name="tunnel", radio_material=rock)])
    result.tx_array = result.rx_array = PlanarArray(num_rows=1, num_cols=1, pattern="iso", polarization="V")
    result.add(Transmitter("tx", [float(v) for v in tx_m]))
    for i, place in enumerate(rx_m):
        result.add(Receiver(f"rx{i}", [float(v) for v in place]))
    return result


def field(tunnel, bounces, samples, diffraction=False):
    """Complex gain at each receiver, and number of rays found."""
    paths = PathSolver()(tunnel, max_depth=bounces, samples_per_src=samples, max_num_paths_per_src=samples, los=True,
                         specular_reflection=True, diffuse_reflection=False, refraction=False, diffraction=diffraction)
    gain, delay = paths.cir(out_type="numpy", normalize_delays=False)
    count = len(tunnel.receivers)
    gain, found = gain.reshape(count, -1), delay.reshape(count, -1) >= 0
    return (gain * found).sum(1), found.sum(1)


def image_field(frequency_hz, width_m, height_m, distance_m, tx, rx, bounces):
    """The same rays, computed one by one from the images of the transmitter. tx and rx from the axis."""
    k = 2 * np.pi * frequency_hz / SPEED_OF_LIGHT_M_S
    eps = complex_permittivity(frequency_hz, EPS, SIGMA)
    n = np.arange(-bounces, bounces + 1)
    dx = (n * width_m + (-1.0) ** n * tx[0] - rx[0])[:, None]
    dy = (n * height_m + (-1.0) ** n * tx[1] - rx[1])[None, :]
    r = np.sqrt(dx**2 + dy**2 + distance_m**2)
    rays = (np.exp(-1j * k * r) / r * reflection(np.abs(dx) / r, eps, False) ** np.abs(n)[:, None]
            * reflection(np.abs(dy) / r, eps, True) ** np.abs(n)[None, :])
    return rays[np.abs(n)[:, None] + np.abs(n)[None, :] <= bounces].sum() / (2 * k)


def level_db(values):
    return 10 * np.log10(np.mean(np.abs(values) ** 2))


def straight():
    width, height = 1.5, 2.0
    print("straight smooth tunnel 1.5 m x 2.0 m. Mean loss over +-10 % of the distance, dB")
    for name, tx, rx in (("off axis", (-0.075, -0.08), (0.045, 0.1)), ("on the axis", (0, 0), (0, 0))):
        for frequency, distance, bounces, samples in ((869.5e6, 40, 14, 10**6), (869.5e6, 80, 16, 10**6),
                                                      (2.44e9, 40, 14, 10**6), (2.44e9, 80, 16, 10**6)):
            d = np.linspace(0.9, 1.1, 8) * distance
            quads = []
            for a, b in (((0, 0), (0, height)), ((0, height), (width, height)), ((width, height), (width, 0)), ((width, 0), (0, 0))):
                quads.append([(-1, *a), (-1, *b), (300, *b), (300, *a)])
            place = lambda p: (width / 2 + p[0], height / 2 + p[1])
            sionna, found = field(scene(quads, frequency, (0, *place(tx)), [(v, *place(rx)) for v in d]), bounces, samples)
            images = [image_field(frequency, width, height, v, tx, rx, bounces) for v in d]
            exact = [image_field(frequency, width, height, v, tx, rx, 80) for v in d]
            print(f"{name:11} {frequency / 1e6:6.1f} MHz {distance:3} m, {bounces} bounces: {found.min()} to {found.max()} rays of "
                  f"{2 * bounces * (bounces + 1) + 1} | Sionna {-level_db(sionna):5.1f}, same rays by hand {-level_db(images):5.1f}, "
                  f"all rays {-level_db(exact):5.1f}", flush=True)


def corner(mhz, bounces, samples, to_corner_m, main_m=1.8, side_m=1.5, height_m=2.3):
    """Loss compared with a straight tunnel of the same total length, with antennas near the axis."""
    w, start, stop = main_m / 2, to_corner_m - side_m / 2, to_corner_m + side_m / 2
    end, far = to_corner_m + 15, main_m / 2 + 45
    def wall(a, b):
        return [(*a, 0), (*b, 0), (*b, height_m), (*a, height_m)]
    quads = [wall((-1, -w), (end, -w)), wall((-1, w), (start, w)), wall((stop, w), (end, w)),
             wall((start, w), (start, far)), wall((stop, w), (stop, far))]
    for z in (0, height_m):
        quads += [[(-1, -w, z), (-1, w, z), (end, w, z), (end, -w, z)], [(start, w, z), (start, far, z), (stop, far, z), (stop, w, z)]]
    after = (8, 20, 35)
    rx = [(to_corner_m + 0.05, w + v, 1.25) for c in after for v in np.linspace(c - 2, c + 2, 8)]
    gain, found = field(scene(quads, mhz * 1e6, (0, -0.07, 1.2), rx), bounces, samples, diffraction=True)
    model = Tunnel(mhz * 1e6, main_m, height_m)
    loss = [-level_db(g) - model.loss_db(to_corner_m + w + c, (w - 0.07, 1.2), (w + 0.05, 1.25))[0]
            for g, c in zip(gain.reshape(3, 8), after)]
    print(f"corner, {mhz} MHz, {to_corner_m} m before it, {bounces} bounces, {samples} samples, {found.min()} to {found.max()} rays: "
          f"loss {', '.join(f'{v:.1f} dB at {c} m' for v, c in zip(loss, after))}", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "straight":
        straight()
    else:
        corner(float(sys.argv[2]), int(sys.argv[3]), int(float(sys.argv[4])), float(sys.argv[5]))
