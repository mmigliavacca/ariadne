"""Radio loss in a rectangular tunnel with lossy walls, seen as a sum of waveguide modes.

Vertical antennas unless stated. Coordinates: x across from a side wall, y up from the floor.
"""

import numpy as np

SPEED_OF_LIGHT_M_S = 299_792_458.0
VACUUM_PERMITTIVITY_F_M = 8.854e-12
DB_PER_NEPER_POWER = 10 / np.log(10)


def complex_permittivity(frequency_hz, rel_permittivity, conductivity_s_m):
    return rel_permittivity - 1j * conductivity_s_m / (2 * np.pi * frequency_hz * VACUUM_PERMITTIVITY_F_M)


def reflection(sin_grazing, permittivity, field_crosses_wall):
    """Fresnel coefficient. The field crosses the wall when it is perpendicular to it."""
    root = np.sqrt(permittivity - 1 + sin_grazing**2)
    normal = permittivity * sin_grazing if field_crosses_wall else sin_grazing
    return (normal - root) / (normal + root)


def across(size_m, orders, k, eps, field_crosses_wall):
    """Complex wavenumber across one dimension: the wave must repeat itself after two reflections."""
    wavenumber = orders * np.pi / size_m + 0j
    for _ in range(100):
        rho = reflection(wavenumber / k, eps, field_crosses_wall)
        wavenumber = 0.5 * wavenumber + 0.5 * (orders * np.pi - 1j * np.log(-rho)) / size_m
    return wavenumber, reflection(wavenumber / k, eps, field_crosses_wall)


def standing_wave(position_m, size_m, wavenumber, rho):
    """Field of each mode, scaled so that the integral of its square over the tunnel is 1."""
    square = ((np.exp(2j * wavenumber * size_m) - 1) / (2j * wavenumber)
              + rho**2 * (1 - np.exp(-2j * wavenumber * size_m)) / (2j * wavenumber) + 2 * rho * size_m)
    return (np.exp(1j * wavenumber * position_m) + rho * np.exp(-1j * wavenumber * position_m)) / np.sqrt(square)


class Tunnel:
    """Modes of a straight tunnel at one frequency.

    size_factor shrinks the section used for the wall loss: uneven walls make the wave lose
    as much as in a narrower tunnel. tilt_deg is the RMS angle of walls that are not parallel.
    """

    def __init__(self, frequency_hz, width_m, height_m, rel_permittivity=8.9, conductivity_s_m=0.15,
                 size_factor=1.0, tilt_deg=0.0, polarisation="vertical"):
        self.width_m, self.height_m = width_m, height_m
        self.wavelength_m = SPEED_OF_LIGHT_M_S / frequency_hz
        self.eps = complex_permittivity(frequency_hz, rel_permittivity, conductivity_s_m)
        self.vertical = polarisation == "vertical"
        k = 2 * np.pi / self.wavelength_m
        p, q = np.meshgrid(np.arange(1, int(2 * width_m / self.wavelength_m) + 1),
                           np.arange(1, int(2 * height_m / self.wavelength_m) + 1), indexing="ij")
        travels = (p / width_m) ** 2 + (q / height_m) ** 2 < 0.98 * (2 / self.wavelength_m) ** 2
        self.p, self.q = p[travels], q[travels]
        self.kx, self.rho_x, self.ky, self.rho_y, self.beta = self._solve(k, width_m, height_m)
        beta = self.beta if size_factor == 1 else self._solve(k, width_m * size_factor, height_m * size_factor)[4]
        tilt_loss = np.pi**2 * np.radians(tilt_deg) ** 2 / self.wavelength_m
        self.loss_np_per_m = 2 * np.abs(beta.imag) + tilt_loss

    def _solve(self, k, width_m, height_m):
        kx, rho_x = across(width_m, self.p, k, self.eps, not self.vertical)
        ky, rho_y = across(height_m, self.q, k, self.eps, self.vertical)
        return kx, rho_x, ky, rho_y, np.sqrt(k**2 - kx**2 - ky**2)

    def slope_db_per_m(self):
        """Loss far from the antennas, where only the slowest mode is left."""
        return DB_PER_NEPER_POWER * self.loss_np_per_m.min()

    def shape(self, x_m, y_m):
        return (standing_wave(x_m, self.width_m, self.kx, self.rho_x)
                * standing_wave(y_m, self.height_m, self.ky, self.rho_y))

    def coupling(self, tx_xy_m, rx_xy_m):
        """Power carried from one isotropic antenna to the other by each mode, before any loss."""
        # 4 pi / (2 beta) per mode, times the wavelength / 4 pi of an isotropic receiver
        return np.abs(self.wavelength_m / (2 * self.beta) * self.shape(*tx_xy_m) * self.shape(*rx_xy_m)) ** 2

    def loss_db(self, distance_m, tx_xy_m, rx_xy_m, slowest_gain_db=0.0):
        """Local mean of the loss between isotropic antennas: the powers of the modes are added.

        slowest_gain_db: correction to the mode that travels farthest, for walls that change its shape.
        """
        decay = np.exp(-np.outer(np.atleast_1d(distance_m), self.loss_np_per_m))
        coupling = self.coupling(tx_xy_m, rx_xy_m)
        coupling[self.loss_np_per_m.argmin()] *= 10 ** (slowest_gain_db / 10)
        return -10 * np.log10(np.maximum(decay @ coupling, 1e-30))


def ray_loss_db(frequency_hz, width_m, height_m, distance_m, tx_xy_m, rx_xy_m,
                rel_permittivity=8.9, conductivity_s_m=0.15, images=60):
    """Loss by image rays, to check the modes. Smooth walls, vertical polarisation, coherent sum."""
    k = 2 * np.pi * frequency_hz / SPEED_OF_LIGHT_M_S
    eps = complex_permittivity(frequency_hz, rel_permittivity, conductivity_s_m)
    n = np.arange(-images, images + 1)
    def offsets(size, tx, rx):
        # Centred coordinates; the image of order n lies at n * size, mirrored when n is odd
        return n * size + np.where(n % 2 == 0, 1, -1) * (tx - size / 2) - (rx - size / 2)
    dx = offsets(width_m, tx_xy_m[0], rx_xy_m[0])[:, None]
    dy = offsets(height_m, tx_xy_m[1], rx_xy_m[1])[None, :]
    loss = []
    for z in np.atleast_1d(distance_m):
        r = np.sqrt(dx**2 + dy**2 + z**2)
        field = (np.exp(-1j * k * r) / r
                 * reflection(np.abs(dx) / r, eps, False) ** np.abs(n)[:, None]
                 * reflection(np.abs(dy) / r, eps, True) ** np.abs(n)[None, :])
        loss.append(-20 * np.log10(np.abs(field.sum()) / (2 * k)))
    return np.array(loss)


def overlap(low_m, high_m, size_m, wavenumber, rho):
    """Integral of the product of every pair of modes over a part of one dimension (order by order)."""
    # Gauss points are enough: the fastest mode changes over half a wavelength
    nodes, weights = np.polynomial.legendre.leggauss(40)
    points = low_m + (nodes + 1) / 2 * (high_m - low_m)
    waves = np.stack([standing_wave(p, size_m, wavenumber, rho) for p in points])
    return (waves * weights[:, None] * (high_m - low_m) / 2).T @ waves


def body_loss_db(tunnel, distance_m, tx_xy_m, rx_xy_m, bodies, rng, draws=200, body_height_m=1.75):
    """Extra loss of each random draw when people stand between two antennas.

    bodies: list of (distance from the transmitter in m, width of the body in m). Each body is an
    absorbing screen: what is left of the field after it is split into modes again. Its position
    across the tunnel is random. Diffraction at the edges is only approximate below about 1 m from an antenna.
    """
    start = tunnel.wavelength_m / (2 * tunnel.beta) * tunnel.shape(*tx_xy_m)
    end = tunnel.shape(*rx_xy_m)
    step = 1j * tunnel.beta.real + tunnel.loss_np_per_m / 2
    clear, blocked = np.empty(draws), np.empty(draws)
    for i in range(draws):
        total = distance_m * rng.uniform(0.95, 1.05)
        clear[i] = np.abs(end @ (start * np.exp(-step * total))) ** 2
        field, position = start, 0.0
        for at_m, width_m in bodies:
            at_m = min(max(at_m + rng.uniform(-0.5, 0.5), 0.3), total - 0.3)
            left = rng.uniform(0.05, tunnel.width_m - width_m - 0.05)
            field = field * np.exp(-step * (at_m - position))
            shadow = (overlap(left, left + width_m, tunnel.width_m, tunnel.kx, tunnel.rho_x)
                      * overlap(0, body_height_m, tunnel.height_m, tunnel.ky, tunnel.rho_y))
            field, position = field - shadow @ field, at_m
        blocked[i] = np.abs(end @ (field * np.exp(-step * (total - position)))) ** 2
    return 10 * np.log10(clear.mean() / blocked)
