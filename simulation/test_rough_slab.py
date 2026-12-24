import numpy as np
import pytest

from propagation import Tunnel
from rough_slab import Slab, antenna_gain_db, rough_loss_db_per_m
from walls import correlated


def test_smooth_slabs_add_up_to_the_smooth_tunnel():
    total = sum(rough_loss_db_per_m(869.5e6, size, crossing, 0, 1)[0] for size, crossing in ((1.5, False), (2.0, True)))
    assert total == pytest.approx(Tunnel(869.5e6, 1.5, 2.0).slope_db_per_m(), rel=0.01)


def test_two_parallel_walls_shifted_sideways_lose_nothing_more():
    # Same width, tunnel that drifts slowly to one side: the wave follows it
    slab = Slab(869.5e6, 1.5, False, 0.3)
    shift = 0.05 * np.sin(np.arange(2000) * 0.05 / 20)
    level = slab.power_db(shift, -shift, 0.05)
    assert -(level[-1] - level[0]) / (1999 * 0.05) == pytest.approx(slab.smooth_loss_db_per_m(), rel=0.1)


def test_small_roughness_adds_loss_with_the_square_of_its_height():
    smooth = rough_loss_db_per_m(2.44e9, 1.5, False, 0, 0.3)[0]
    small, double = (rough_loss_db_per_m(2.44e9, 1.5, False, h, 0.3, range(3))[0] - smooth for h in (0.01, 0.02))
    assert double / small == pytest.approx(4, rel=0.15)


@pytest.mark.parametrize("size, crossing, roughness, correlation, full_wave", [
    # dB per 100 m from openEMS at 869.5 MHz, mean of two seeds. See docs/experiments/rock-model-001.md
    (1.5, False, 0.05, 0.3, 9.2), (1.5, False, 0.1, 0.3, 19.8), (2.0, True, 0.05, 0.3, 21.3), (2.0, True, 0.1, 0.3, 22.3)])
def test_agrees_with_the_full_wave_simulation(size, crossing, roughness, correlation, full_wave):
    loss = 100 * rough_loss_db_per_m(869.5e6, size, crossing, roughness, correlation)[0]
    assert loss == pytest.approx(full_wave, rel=0.1)


def test_flat_walls_leave_the_antenna_gain_alone():
    assert antenna_gain_db(2.44e9, 1.5, False, 0, 0.3, [0.1, 0.3], range(1), 5) == pytest.approx([0, 0], abs=0.05)


def test_random_walls_have_the_requested_height_and_correlation():
    surface = correlated(np.random.default_rng(0), (200_000,), 0.05, 0.4)
    assert surface.std() == pytest.approx(1, rel=0.03)
    assert np.mean(surface[8:] * surface[:-8]) == pytest.approx(np.exp(-1), abs=0.03)
