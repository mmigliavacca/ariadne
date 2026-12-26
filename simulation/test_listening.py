import numpy as np
import pytest

from battery import use_of_time
from chain import Chain
from clock import Clocks
from listening import Listening, distances, farther_of_two, late_map
from run import load
from test_chain import BANDS, QUIET, network
from turns import RelayMap

GUARD_S = 0.0015
CLOCK = {"switch_s": 0.0003, "hop_delay_s": 1e-6, "error_ppm": 40, "timestamp_error_s": 15e-6}


def follow(rule, lost=(), rounds=12, clock=CLOCK, relays=6):
    """Rounds that pass before the alarm of the person at the end arrives, with a relay lost from round 4."""
    margins, kinds = network(relays)
    alive = np.ones((1, len(kinds)), bool)
    chain = Chain(QUIET, BANDS, [margins], kinds, alive.copy(), np.random.default_rng(0),
                  clocks=Clocks(clock, alive.shape, np.random.default_rng(1)))
    chain.listening = Listening(rule, chain, relays, GUARD_S)
    alarms, confirmed = np.zeros((2, 1, len(kinds), 1), bool)
    raised_s = np.full((1, len(kinds), 1), np.inf)
    spent = []
    for r in range(4 + rounds):
        if r == 4:
            chain.alive[0, list(lost)] = False
            raised_s[0, -1, 0] = -1
        chain.run_round(alarms, raised_s, confirmed)
        spent.append(chain.listening.end_round(chain)[0])
        if alarms[0, 0, 0]:
            return r - 4, spent
    return None, spent


def test_distances_count_the_steps_in_the_map():
    relay_map = RelayMap()
    for node, after in ((1, 0), (2, 1), (3, 2), (4, 1)):
        relay_map.add(node, after)
    assert distances(relay_map, 5).tolist() == [
        [0, 1, 2, 3, 2], [1, 0, 1, 2, 1], [2, 1, 0, 1, 2], [3, 2, 1, 0, 3], [2, 1, 2, 3, 0]]


@pytest.mark.parametrize("steps, rounds", [(1, None), (2, 0), (99, 0)])
def test_one_step_is_not_enough_when_a_relay_is_lost(steps, rounds):
    assert follow({"steps": steps}, lost=[3])[0] == rounds


def test_without_losses_one_step_is_enough():
    assert follow({"steps": 1})[0] == 0


def test_whoever_misses_a_neighbour_listens_to_everybody():
    assert follow({"steps": 1, "when_missing": True}, lost=[3])[0] == 1


def test_a_clock_too_wrong_wakes_the_node_at_the_wrong_moment():
    assert follow({"steps": 2}, clock={**CLOCK, "error_ppm": 20000})[0] != 0


def test_the_time_spent_listening_is_that_of_the_battery_estimate():
    cfg = load("simulation/battery.json")
    cfg = {**cfg, "chain": QUIET["chain"], "traffic": QUIET["traffic"]}
    chain_round = follow({"steps": 2}, relays=6)[1][3]
    margins, kinds = network(6)
    chain = Chain(QUIET, BANDS, [margins], kinds, np.ones((1, 7), bool), np.random.default_rng(0))
    round_s, _, listening_s = use_of_time(cfg, [b.radio for b in BANDS], chain.maps[0])
    assert round_s == pytest.approx(chain.round_s[0])
    assert chain_round == pytest.approx([listening_s[n] for n in range(7)])


def test_a_late_map_puts_people_after_an_earlier_relay():
    relay_map = RelayMap()
    for node, after in ((1, 0), (2, 1), (3, 2), (4, 3), (5, 4)):  # 4 and 5 are people
        relay_map.add(node, after)
    late_map(relay_map, 4, 1)
    assert (relay_map.parent[4], relay_map.parent[5]) == (2, 4)
    late_map(relay_map, 4, -1)
    assert relay_map.parent[4] == 3
    late_map(relay_map, 4, -1)
    assert relay_map.parent[4] == 3  # nothing beyond the last relay


def test_farther_of_the_two_relays_heard_best():
    relay_map = RelayMap()
    for node, after in ((1, 0), (2, 1), (3, 2), (4, 1), (5, 1), (6, 5)):  # 4, 5 and 6 are people, 6 hears no relay
        relay_map.add(node, after)
    heard_db = np.zeros((7, 7))
    heard_db[4, :4] = 0, 30, 20, 5
    heard_db[5, :4] = 0, 30, 5, 5
    farther_of_two(relay_map, 4, heard_db, 10)
    assert [relay_map.parent[p] for p in (4, 5, 6)] == [2, 1, 2]
