import numpy as np
import pytest

from fork import CROSS, MAIN, SIDE, Fork
from run import load

CFG = load("simulation/relay_chain_fork.json")


@pytest.fixture(scope="module")
def fork():
    fork = Fork(CFG, {"walls": "concrete", "corners_per_km": 0}, "D LoRa 2.4 GHz", 1)
    fork.place()
    return fork


def test_paths_between_the_tunnels(fork):
    branches, places_m = np.array([0, 0, 1]), np.array([2900.0, 3100.0, 3200.0])
    views, own, other = fork.view(1, 3050.0, branches, places_m)
    assert views.tolist() == [SIDE, CROSS, SIDE]
    # 150 m through the junction, 50 m + 100 m to the other tunnel, 150 m along the side tunnel
    assert np.abs(own - other).tolist() == [150, 150, 150]
    assert fork.view(0, 3100.0, branches, places_m)[0].tolist() == [MAIN, MAIN, CROSS]


def test_the_corner_costs_only_the_links_that_turn(fork):
    at = np.array([3100.0])
    straight = fork.margins_db(0, 0, 2900.0, np.array([0]), at, 0, faded=False)
    turned = fork.margins_db(0, 0, 2900.0, np.array([1]), at, 0, faded=False)
    crossing = fork.margins_db(0, 0, 3000.0, np.array([1]), at + 100, 0, faded=False)
    assert straight == crossing  # a relay in the crossing sees both tunnels
    assert straight - turned > 20


def test_links_are_the_same_in_both_directions(fork):
    here = fork.margins_db(0, 1, 3050.0, np.array([0]), np.array([3100.0]), 0, faded=False)
    back = fork.margins_db(0, 0, 3100.0, np.array([1]), np.array([3050.0]), 0, faded=False)
    assert here == pytest.approx(back)


def test_every_relay_hears_two_others_and_can_be_lost(fork):
    links = fork.relay_links_db()
    assert fork.weak_links == 0
    assert (np.sort(links, axis=1)[:, -2] >= 10).all()
    assert fork.losses_survived() == 1
