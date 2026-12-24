import json

import numpy as np
import pytest

from propagation import Tunnel, body_loss_db, ray_loss_db
from validate import best_fit, rock_errors_db, strip_loss_db


def test_rays_without_walls_give_free_space_loss():
    # 20 log10(4 pi d / wavelength) at 869.5 MHz and 100 m
    loss = ray_loss_db(869.5e6, 1.5, 2.0, [100], (0.75, 1), (0.75, 1), images=0)
    assert loss[0] == pytest.approx(20 * np.log10(4 * np.pi * 100 * 869.5e6 / 299_792_458), abs=0.01)


@pytest.mark.parametrize("mhz, position", [(869.5, (0.75, 1)), (2440, (0.75, 1)), (2440, (0.1, 1.5))])
def test_modes_agree_with_rays_far_from_the_antenna(mhz, position):
    z = np.linspace(130, 170, 40)
    gap = Tunnel(mhz * 1e6, 1.5, 2.0).loss_db(z, position, position) - ray_loss_db(
        mhz * 1e6, 1.5, 2.0, z, position, position)
    assert abs(10 * np.log10(np.mean(10 ** (gap / 10)))) < 3


@pytest.mark.parametrize("mhz, measured", [(915, 14.16), (2450, 2.03)])
def test_slope_matches_the_measured_concrete_tunnel(mhz, measured):
    assert 100 * Tunnel(mhz * 1e6, 1.8, 2.35).slope_db_per_m() == pytest.approx(measured, rel=0.1)


def test_modes_are_orthogonal():
    from propagation import overlap
    tunnel = Tunnel(869.5e6, 1.5, 2.0)
    one_dimension = tunnel.q == 1
    product = overlap(0, 1.5, 1.5, tunnel.kx[one_dimension], tunnel.rho_x[one_dimension])
    assert np.abs(product - np.eye(len(product))).max() < 0.15
    assert np.abs(np.diag(product) - 1).max() < 1e-9


def test_rock_values_in_the_configuration_are_the_fitted_ones():
    with open("simulation/validation.json") as file:
        cfg = json.load(file)
    with open("simulation/mesh.json") as file:
        rock = json.load(file)["walls"]["rock"]
    a, b = best_fit(rock_errors_db(cfg), range(len(cfg["rock"])))
    assert (cfg["size_factors"][a], cfg["tilts_deg"][b]) == (rock["size_factor"], rock["tilt_deg"])


def test_a_body_as_wide_as_nothing_costs_nothing():
    tunnel = Tunnel(869.5e6, 1.5, 2.0)
    loss = body_loss_db(tunnel, 100, (0.75, 1), (0.75, 1), [], np.random.default_rng(0), draws=200)
    assert np.median(loss) == pytest.approx(0, abs=1)
    assert strip_loss_db(2.44e9, 1e-6, 1, 1) == pytest.approx(0, abs=0.01)
