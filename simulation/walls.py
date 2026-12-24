"""Random rough walls, shared by every method so that they all see the same rock."""

import numpy as np


def correlated(rng, shape, step_m, correlation_m):
    """Gaussian random surface with unit RMS and correlation exp(-(distance / correlation_m)^2).

    shape is (points along the tunnel,) or (points along the tunnel, points across the wall).
    """
    noise = np.fft.fftn(rng.standard_normal([2 * n for n in shape]))  # twice as long, then cut: no wrap-around
    squared = sum(np.meshgrid(*[(2 * np.pi * np.fft.fftfreq(2 * n, step_m)) ** 2 for n in shape],
                              indexing="ij", sparse=True))
    amplitude = np.exp(-squared * correlation_m**2 / 8)
    surface = np.fft.ifftn(noise * amplitude).real / np.sqrt(np.mean(amplitude**2))
    return surface[tuple(slice(n) for n in shape)]


def fade_in(z_m, start_m, length_m=1.0):
    """0 before start_m, 1 after start_m + length_m. Keeps the walls smooth where the wave is launched."""
    return 0.5 - 0.5 * np.cos(np.pi * np.clip((z_m - start_m) / length_m, 0, 1))
