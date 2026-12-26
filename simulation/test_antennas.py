import numpy as np
import pytest

pytest.importorskip("PyNEC")

from antennas import admittances, coupling_db, horizontal_gain_dbi, wire  # noqa: E402

MHZ = 299.792458  # one metre of wavelength
FEED = 26


def pair(spacing_m, radius_mm=0.01):
    return [wire((x, 0, 0), (x, 0, 500), 51, radius_mm) for x in (0, 1000 * spacing_m)], [(1, FEED), (2, FEED)]


def test_half_wave_dipole():
    wires, _ = pair(1)
    assert horizontal_gain_dbi(wires[:1], [(1, FEED)] * 2, 0, MHZ).max() == pytest.approx(2.15, abs=0.05)


def test_mutual_impedance_of_two_dipoles():
    """Textbook: Z11 = 73 + 42j, Z21 = -12.5 - 29.9j ohm at half a wavelength, for a wire with no thickness."""
    z = np.linalg.inv(admittances(*pair(0.5, radius_mm=1e-9), MHZ))
    assert z[0, 0] == pytest.approx(73 + 42.5j, abs=3)
    assert z[1, 0] == pytest.approx(-12.5 - 29.9j, abs=2)


def test_best_match_is_an_upper_limit_and_reciprocal():
    y = admittances(*pair(0.2), MHZ)
    assert y[0, 1] == pytest.approx(y[1, 0], rel=1e-3)
    with_50, best = coupling_db(y)
    assert with_50 < best < 0


def test_far_antennas_follow_free_space():
    """10 wavelengths apart: Friis with twice the gain of a dipole."""
    _, best = coupling_db(admittances(*pair(10), MHZ))
    assert best == pytest.approx(2 * 2.15 - 20 * np.log10(4 * np.pi * 10), abs=0.2)
