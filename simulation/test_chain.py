import numpy as np
import pytest

from chain import (Chain, airtime_per_round_s, attach_people, clear_stretches, follow_alarms, packet_airtime_s,
                   round_period_s, turn_time_s)
from mesh import RELAY, WORN
from run import load, setup
from run_chain import crowded_map
from turns import turns

CFG = load("simulation/relay_chain.json")
QUIET = {**CFG, "rice_k_fixed_db": 60, "rice_k_moving_db": 60}
_, BANDS = setup(CFG, {}, "D LoRa 2.4 GHz", 0)


def network(relays=6, margin_db=60, reach=2):
    """A line of relays that hear each other up to reach steps away, and one person at the end."""
    n = relays + 1
    step = np.abs(np.subtract.outer(np.arange(n), np.arange(n)))
    margins = np.where((step > 0) & (step <= reach), margin_db - step, -200).astype(np.float32)[None]
    return margins, np.array([RELAY] * relays + [WORN])


def one_alarm(margins, kinds, lost=(), rounds=1):
    alive = np.ones((1, len(kinds)), bool)
    alive[0, list(lost)] = False
    chain = Chain(QUIET, BANDS, [margins], kinds, alive, np.random.default_rng(0))
    alarms, confirmed = np.zeros((2, 1, len(kinds), 1), bool)
    raised_s = np.full((1, len(kinds), 1), np.inf)
    raised_s[0, -1, 0] = 0
    for _ in range(rounds):
        learnt, known, presence = chain.run_round(alarms, raised_s, confirmed)
        confirmed[:, 0] = alarms[:, 0]
        raised_s[raised_s == 0] = -1
    return chain, learnt, known, presence


def test_people_are_attached_after_the_relay_they_hear_best():
    margins, _ = network()
    assert turns(attach_people(margins[0], 6, 10)) == [0, 1, 2, 3, 4, 5, 6, 5, 4, 3, 2, 1, 0]


def test_an_alarm_takes_one_round_with_perfect_links():
    margins, kinds = network(reach=1)
    chain, learnt, _, presence = one_alarm(margins, kinds)
    # The base hears it from relay 1, one turn before the end of the round
    assert learnt[0, 0, 0] == pytest.approx(chain.ends_s[0, -2])
    assert presence.all()


def test_an_alarm_raised_while_the_person_is_sending_waits_for_the_next_round():
    margins, kinds = network()
    alive = np.ones((1, len(kinds)), bool)
    chain = Chain(QUIET, BANDS, [margins], kinds, alive, np.random.default_rng(0))
    alarms, confirmed = np.zeros((2, 1, len(kinds), 1), bool)
    turn = chain.order[0].tolist().index(len(kinds) - 1)
    raised_s = np.full((1, len(kinds), 1), np.inf)
    raised_s[0, -1, 0] = chain.starts_s[0, turn] + 1e-4
    assert np.isinf(chain.run_round(alarms, raised_s, confirmed)[0][0, 0, 0])
    assert np.isfinite(chain.run_round(alarms, raised_s - chain.round_s[0], confirmed)[0][0, 0, 0])


def test_the_confirmation_reaches_the_sender_in_the_next_round():
    margins, kinds = network()
    _, _, known, _ = one_alarm(margins, kinds, rounds=2)
    assert np.isfinite(known).all()


@pytest.mark.parametrize("lost", range(1, 6))
def test_one_lost_relay_is_skipped(lost):
    margins, kinds = network()
    _, learnt, _, presence = one_alarm(margins, kinds, [lost])
    assert np.isfinite(learnt[0, 0, 0])
    assert (~presence[0]).nonzero()[0].tolist() == [lost]


def test_two_lost_relays_cut_the_network():
    margins, kinds = network()
    _, learnt, _, _ = one_alarm(margins, kinds, [2, 3], rounds=4)
    assert np.isinf(learnt[0, 0, 0])


def test_round_time_counts_every_turn():
    margins, kinds = network()
    chain = one_alarm(margins, kinds)[0]
    radio = [b.radio for b in BANDS]
    out_s, back_s = turn_time_s(CFG, radio, 48), turn_time_s(CFG, radio, 93)
    assert chain.round_s == pytest.approx(6 * out_s + 7 * back_s + back_s)


def test_each_trial_has_the_round_of_its_own_map():
    """Two people after the last relay, or one after the other: one more message goes out in the second case."""
    margins = np.full((2, 6, 6), -200, np.float32)
    for trial, links in enumerate(([(3, 4), (3, 5)], [(3, 4), (4, 5)])):
        for a, b in [(0, 1), (1, 2), (2, 3), *links]:
            margins[trial, a, b] = margins[trial, b, a] = 60
    kinds = np.array([RELAY] * 4 + [WORN] * 2)
    chain = Chain(QUIET, BANDS, [margins], kinds, np.ones((2, 6), bool), np.random.default_rng(0))
    radio = [b.radio for b in BANDS]
    shorter_s = turn_time_s(CFG, radio, 93) - turn_time_s(CFG, radio, 48)
    assert chain.round_s[0] - chain.round_s[1] == pytest.approx(shorter_s)


def test_airtime_of_the_reference_packet_is_the_one_of_the_screening():
    fsk = CFG["radios"]["FSK 869.5 MHz 50 kbit/s"]
    assert packet_airtime_s(CFG, fsk, 48) == pytest.approx(0.0096)


def test_a_stretch_is_not_clear_with_a_person_near_it():
    clear = clear_stretches(np.array([0, 100, 200, 300, 400, 310.0]), np.array([RELAY] * 5 + [WORN]))
    assert clear[0, 1] and clear[0, 2] and clear[1, 2]
    assert not clear[1, 3] and not clear[3, 4] and not clear[2, 4]
    assert not clear[0, 3]


def test_a_branch_follows_its_junction_in_the_turns():
    margins, _ = network(relays=5)
    order = turns(attach_people(margins[0], 5, 10, parents=[None, 0, 1, 2, 1]))
    assert order[:7] == [0, 1, 2, 3, 2, 1, 4]


def test_airtime_of_the_first_relay_with_everybody_after_it():
    """By hand: FSK at 50 kbit/s with 12 B besides the packet. 11 branches: 10 people and the next relay."""
    fsk = CFG["radios"]["FSK 869.5 MHz 50 kbit/s"]
    order = crowded_map(5, 10, 0, 1)
    busy_s = airtime_per_round_s(CFG, fsk, order)
    assert busy_s[1] == busy_s.max() == pytest.approx((60 + 11 * 105) * 8 / 50e3)
    assert busy_s[-1] == pytest.approx(105 * 8 / 50e3)  # a person sends once


def test_the_wait_keeps_every_node_under_the_airtime_share():
    fsk, lora = CFG["radios"]["FSK 869.5 MHz 50 kbit/s"], CFG["radios"]["LoRa 2.4 GHz SF7/812"]
    order = crowded_map(1, 10, 2, 1)
    cfg = {**CFG, "chain": {**CFG["chain"], "airtime_share": 0.08}}
    period_s = round_period_s(cfg, [fsk, lora], order, 0.5)
    assert airtime_per_round_s(cfg, fsk, order).max() / period_s == pytest.approx(0.08)
    assert round_period_s(cfg, [lora], order, 0.5) == 0.5  # no limit at 2.4 GHz
    assert round_period_s(cfg, [fsk], order, 60) == 60


def test_an_alarm_raised_during_the_wait_leaves_with_the_next_round():
    margins, kinds = network()
    cfg = {**QUIET, "chain": {**CFG["chain"], "shortest_round_s": 20}}
    alive = np.ones((1, len(kinds)), bool)
    result = follow_alarms(cfg, BANDS, [margins], kinds, alive, {"alarms": 1}, np.random.default_rng(0))
    turns_s = Chain(QUIET, BANDS, [margins], kinds, alive, np.random.default_rng(0)).round_s[0]
    assert result["round_s"] == 20 and 0 < result["latency_s"][0] < 20 + turns_s
