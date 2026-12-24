import numpy as np
import pytest

from mesh import (Band, Route, connected, flood, packet_success, place_relays, rice_db, rough_table)
from propagation import Tunnel
from run import load, setup

CFG = load("simulation/mesh.json")
QUIET = {**CFG, "rice_k_fixed_db": 60}


def chain(margin_db, n=6):
    margins = np.full((1, n, n), -200, np.float32)
    for i in range(n - 1):
        margins[0, i, i + 1] = margins[0, i + 1, i] = margin_db
    return margins


def run_flood(margins, source, slots=30, alive=None):
    n = margins.shape[1]
    sources = np.zeros((1, n), np.int8)
    sources[0, source] = 1
    alive = np.ones((1, n), bool) if alive is None else alive
    return flood(QUIET, [margins], sources, alive, slots, np.random.default_rng(0), np.zeros(n, bool))


def test_flood_moves_one_hop_for_each_slot_on_perfect_links():
    first, message = run_flood(chain(60), source=5)
    assert first[0].tolist() == [4, 3, 2, 1, 0, -1]
    assert (message == 1).all()


def test_flood_stops_at_a_dead_relay_without_a_second_path():
    alive = np.ones((1, 6), bool)
    alive[0, 3] = False
    _, message = run_flood(chain(60), source=5, alive=alive)
    assert message[0].tolist() == [0, 0, 0, 0, 1, 1]


def test_different_messages_of_equal_power_destroy_each_other():
    margins = np.full((1, 3, 3), -200, np.float32)
    margins[0, 1, [0, 2]] = margins[0, [0, 2], 1] = 40
    sources = np.array([[1, 0, 2]], np.int8)
    _, message = flood(QUIET, [margins], sources, np.ones((1, 3), bool), 20, np.random.default_rng(0),
                       np.zeros(3, bool))
    assert message[0, 1] == 0


def test_packet_success_at_the_sensitivity():
    assert packet_success(np.array(0.0)) == pytest.approx(0.99)
    assert packet_success(np.array(-10.0)) < 1e-4


def test_short_term_fading_keeps_the_mean_power():
    fade = rice_db(np.random.default_rng(0), (200_000,), 0)
    assert np.mean(10 ** (fade / 10)) == pytest.approx(1, rel=0.02)


def test_connected_finds_the_end_of_a_chain():
    alive = np.ones((1, 6), bool)
    assert connected([chain(5)], alive, np.array([0]), 0).all()
    assert connected([chain(-5)], alive, np.array([0]), 0).sum() == 1


def test_corner_costs_nothing_to_a_relay_in_the_junction_and_more_when_far():
    route = Route(CFG, {**CFG["reference"], "corners_per_km": 0}, 0)
    route.corners_m, route.corner_sites = np.array([500.0]), np.array([0])
    loss = route.corner_loss_db(915e6, 430.0, np.array([450.0, 500.0, 570.0]))
    assert loss.tolist() == pytest.approx([0, 0, 40])
    assert route.corner_loss_db(915e6, 490.0, np.array([570.0]))[0] == pytest.approx(30)


@pytest.mark.parametrize("candidate", CFG["candidates"])
def test_every_relay_hears_the_two_before_it(candidate):
    route, bands = setup(CFG, {}, candidate, 0)
    relays_m, weak = place_relays(CFG, bands, route)
    assert weak == 0 and (np.diff(relays_m) >= 0).all()
    margin = CFG["reference"]["rule"]["margin_db"]
    for k in range(1, min(len(relays_m), 40)):
        for back in (1, 2)[:k]:
            cell = round((relays_m[k] - relays_m[k - back]) / CFG["step_m"])
            best = max(float(b.mean_margin_db(relays_m[k - back], relays_m[k])) + b.fading_db(k - back, 501)[cell]
                       for b in bands)
            assert best >= margin


def test_same_seed_gives_the_same_tunnel_to_every_candidate():
    a, _ = setup(CFG, {}, "B FSK 869.5 MHz", 3)
    b, _ = setup(CFG, {}, "C DECT NR+ 1.9 GHz", 3)
    assert (a.corners_m == b.corners_m).all() and (a.wall_draws == b.wall_draws).all()


ROCK = load("simulation/mesh_rock_model.json")


def rough_band(roughness_m, position="off wall", frequency="LoRa 2.4 GHz SF7/812"):
    route = Route(ROCK, {**ROCK["reference"], "relay_position": position, "corners_per_km": 0}, 0)
    route.wall_draws[:] = route.roughness_draw = 0
    ROCK["walls"][route.scenario["walls"]]["roughness_m"], before = (
        roughness_m, ROCK["walls"][route.scenario["walls"]]["roughness_m"])
    band = Band(ROCK, ROCK["radios"][frequency], route)
    ROCK["walls"][route.scenario["walls"]]["roughness_m"] = before
    return band


def test_a_wall_without_roughness_loses_as_much_as_a_smooth_tunnel():
    smooth = Tunnel(2.44e9, 1.5, 2.0)
    assert rough_band(0).slope_db_per_m == pytest.approx(smooth.slope_db_per_m(), rel=0.02)


def test_the_loss_in_the_simulator_is_the_one_of_the_table():
    table = rough_table("simulation/rock_loss.json", 2.44e9, [1.5, 2.0])
    at_10_cm = table["loss_db_per_100m"][table["roughness_m"].index(0.1)]
    assert 100 * rough_band(0.1).slope_db_per_m == pytest.approx(at_10_cm, rel=0.02)


def test_missing_table_is_an_error():
    with pytest.raises(ValueError):
        rough_table("simulation/rock_loss.json", 5.8e9, [1.5, 2.0])
