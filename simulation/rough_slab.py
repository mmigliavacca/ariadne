"""Fast loss of a wave between two rough walls, by following the modes of the local width.

Between steps each mode loses what flat walls of that width would take. At each step the field is
split again into the modes of the new width, so roughness moves power to steeper modes, which the
rock absorbs. Left out: waves scattered straight back, and scattering along the wall sideways.
Checked against openEMS in docs/experiments/rock-model-001.md.
"""

import numpy as np

from propagation import DB_PER_NEPER_POWER, SPEED_OF_LIGHT_M_S, across, complex_permittivity
from walls import correlated


class Slab:
    def __init__(self, frequency_hz, size_m, crossing, spread_m, rel_permittivity=8.9, conductivity_s_m=0.15):
        """crossing: the electric field crosses the two walls. spread_m: how far the width can change."""
        self.k = 2 * np.pi * frequency_hz / SPEED_OF_LIGHT_M_S
        self.size_m = size_m
        self.orders = np.arange(1, max(int(0.97 * self.k * size_m / np.pi), 1) + 1)
        eps = complex_permittivity(frequency_hz, rel_permittivity, conductivity_s_m)
        self.widths_m = np.linspace(max(size_m - spread_m, 0.25 * size_m), size_m + spread_m, 25)
        solved = [across(w, self.orders, self.k, eps, crossing) for w in self.widths_m]
        beta = [np.sqrt(self.k**2 - kx**2 + 0j) for kx, _ in solved]
        # Decaying waves for every order, also those that a narrow point does not let through
        beta = [b.real - 1j * np.abs(b.imag) for b in beta]
        self.table = np.array([(b, kx, rho) for b, (kx, rho) in zip(beta, solved)])

    def smooth_loss_db_per_m(self):
        return 2 * DB_PER_NEPER_POWER * abs(self._modes(self.size_m)[0][0].imag)

    def _modes(self, width_m):
        """Wavenumber along the tunnel, wavenumber across it and wall reflection of each mode."""
        position = np.clip((width_m - self.widths_m[0]) / (self.widths_m[1] - self.widths_m[0]), 0,
                           len(self.widths_m) - 1.001)
        i = int(position)
        return self.table[i] + (position - i) * (self.table[i + 1] - self.table[i])

    def fields(self, low_m, high_m, step_m):
        """Amplitude of each mode along the tunnel, scaled to a total power of 1, starting from the lowest mode.

        low_m and high_m: how far each wall is moved outwards at each step.
        """
        left = -np.asarray(low_m)
        width = self.size_m + np.asarray(low_m) + np.asarray(high_m)
        field = np.zeros(len(self.orders), complex)
        field[0] = 1
        self.level_db = 0.0
        for i in range(len(width)):
            if i:
                field = self._step(left[i - 1], width[i - 1], left[i], width[i], field)
            field = field * np.exp(-1j * self._modes(width[i])[0] * step_m)
            total = np.sum(np.abs(field) ** 2)
            self.level_db += 10 * np.log10(total)
            field = field / np.sqrt(total)
            yield field

    def power_db(self, low_m, high_m, step_m):
        """Power left in the air at each step."""
        return np.array([self.level_db for _ in self.fields(low_m, high_m, step_m)])

    def _step(self, left_a, width_a, left_b, width_b, field):
        """Field split into the modes of section b, from those of section a.

        The overlap of the two sets of modes is not enough when the field crosses the walls: it leaves
        out the slope of the wall. Keeping only its antisymmetric part puts the slope back, to first order.
        """
        low, high = max(left_a, left_b), min(left_a + width_a, left_b + width_b)
        _, ka, ra = self._modes(width_a)
        _, kb, rb = self._modes(width_b)
        def ends(k, rho, left):  # forward and backward part of each mode at the two ends of the common part
            forward = np.exp(1j * k * (np.array([low, high])[:, None] - left))
            return forward, rho / forward
        fa, ba = ends(ka, ra, left_a)
        fb, bb = ends(kb, rb, left_b)
        total = 1j * (kb[:, None] + ka)
        difference = 1j * (kb[:, None] - ka)
        same = np.abs(difference) < 1e-6 / self.size_m
        difference[same] = 1
        overlap = (np.outer(fb[1], fa[1]) - np.outer(fb[0], fa[0]) - np.outer(bb[1], ba[1]) + np.outer(bb[0], ba[0])) / total
        crossed = (np.outer(fb[1], ba[1]) - np.outer(fb[0], ba[0]) - np.outer(bb[1], fa[1]) + np.outer(bb[0], fa[0])) / difference
        crossed[same] = ((np.outer(fb[1], ba[1]) + np.outer(bb[1], fa[1])) * (high - low))[same]
        overlap = _norm(width_b, kb, rb)[:, None] * _norm(width_a, ka, ra) * (overlap + crossed)
        # A real antisymmetric matrix only moves power between modes. Absorption is already in their loss.
        turn = (overlap - overlap.T).real / 2
        term, result = field, field
        for n in range(1, 13):  # exponential of a small rotation between modes
            term = turn @ term / n
            result = result + term
        return result


def _norm(width_m, kx, rho):
    square = ((np.exp(2j * kx * width_m) - 1) / (2j * kx) + rho**2 * (1 - np.exp(-2j * kx * width_m)) / (2j * kx)
              + 2 * rho * width_m)
    return 1 / np.sqrt(square)


def step_length_m(frequency_hz, roughness_m, correlation_m):
    """Short enough to draw the wall, and to move it by a small part of a wavelength in each step."""
    wavelength_m = SPEED_OF_LIGHT_M_S / frequency_hz
    return min(correlation_m / 8, 0.1, 0.08 * wavelength_m * correlation_m / (roughness_m + 1e-9))


def rough_loss_db_per_m(frequency_hz, size_m, crossing, roughness_m, correlation_m, seeds=range(4), length_m=None,
                        **rock):
    """Loss far from the antenna: mean over the seeds, and the value of each seed."""
    slab = Slab(frequency_hz, size_m, crossing, 6.5 * roughness_m + 1e-3, **rock)
    if roughness_m == 0:
        return slab.smooth_loss_db_per_m(), np.array([slab.smooth_loss_db_per_m()])
    step_m = step_length_m(frequency_hz, roughness_m, correlation_m)
    length_m = length_m or 150 * max(correlation_m, 0.3)
    values = []
    for seed in seeds:
        rng = np.random.default_rng([seed, 7])
        count = int(length_m / step_m)
        walls = [np.clip(correlated(rng, (count,), step_m, correlation_m), -3, 3) * roughness_m for _ in range(2)]
        level = slab.power_db(*walls, step_m)
        start = count // 5
        values.append((level[start] - level[-1]) / ((count - 1 - start) * step_m))
    return float(np.mean(values)), np.array(values)


def antenna_gain_db(frequency_hz, size_m, crossing, roughness_m, correlation_m, distances_m, seeds=range(3),
                    length_m=60.0, **rock):
    """Mean power at some distances from the real rock, compared with flat walls. Far from the transmitter."""
    slab = Slab(frequency_hz, size_m, crossing, 6.5 * roughness_m + 1e-3, **rock)
    distances_m = np.array(distances_m)[:, None]
    step_m = step_length_m(frequency_hz, roughness_m, correlation_m)

    def waves(width_m):
        _, kx, rho = slab._modes(width_m)
        return _norm(width_m, kx, rho) * (np.exp(1j * kx * distances_m) + rho * np.exp(-1j * kx * distances_m))

    power = []
    for seed in seeds:
        rng = np.random.default_rng([seed, 7])
        count = int(length_m / step_m)
        low, high = [np.clip(correlated(rng, (count,), step_m, correlation_m), -3, 3) * roughness_m for _ in range(2)]
        for i, field in enumerate(slab.fields(low, high, step_m)):
            if i > count // 4:
                power.append(np.abs(waves(size_m + low[i] + high[i]) @ field) ** 2)
    return 10 * np.log10(np.mean(power, 0) / np.abs(waves(size_m)[:, 0]) ** 2)
