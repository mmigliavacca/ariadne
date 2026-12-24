import numpy as np
import pytest

from chain import Chain, simulate_chain_alarms
from clock import Clocks
from run_chain import tunnel
from test_chain import BANDS, CFG, QUIET, network

SETTINGS = {"error_ppm": 40, "timestamp_error_s": 0, "hop_delay_s": 0, "switch_s": 0.0003, "rounds_before": 4}


def run(settings, rounds, reach=2):
    margins, kinds = network(reach=reach)
    alive = np.ones((1, len(kinds)), bool)
    clocks = Clocks({**SETTINGS, **settings}, alive.shape, np.random.default_rng(1))
    chain = Chain(QUIET, BANDS, [margins], kinds, alive, np.random.default_rng(0), clocks=clocks)
    none = np.zeros((1, len(kinds), 1), bool)
    for _ in range(rounds):
        presence = chain.run_round(none, np.full(none.shape, np.inf), none)[2]
    return chain, clocks, presence


def test_a_clock_drifts_by_its_error():
    clocks = Clocks(SETTINGS, (1, 2), np.random.default_rng(0))
    assert np.abs(clocks.late_s(np.array([10.0]))) == pytest.approx(400e-6)


def test_perfect_clocks_leave_the_whole_pause():
    _, clocks, presence = run({"error_ppm": 0}, 5)
    assert clocks.smallest_gap_s == pytest.approx(CFG["traffic"]["turnaround_s"])
    assert clocks.clashes == 0 and clocks.largest_offset_s == 0 and presence.all()


def test_the_timestamp_error_adds_up_along_the_chain():
    """Each node hears only the next one. The last node is 6 hops away, then hears its relay again, 2 hops later."""
    chain, clocks, _ = run({"error_ppm": 0, "hop_delay_s": 1e-4}, 1, reach=1)
    late = clocks.late_s(np.array([chain.round_s]))[0]
    assert late[6] == pytest.approx(8e-4)


def test_the_drift_stays_bounded_over_many_rounds():
    chain, clocks, presence = run({}, 200)
    assert clocks.largest_offset_s < 2 * 40e-6 * 3 * chain.round_s
    assert clocks.clashes == 0 and presence.all()


def test_very_bad_clocks_overlap_and_lose_messages():
    _, clocks, presence = run({"error_ppm": 20000}, 20)
    assert clocks.clashes > 0 and not presence.all()


def test_perfect_clocks_do_not_change_the_results():
    cfg = {**CFG, "alarms_per_seed": 20}
    place = tunnel(cfg, {}, "D LoRa 2.4 GHz", 0)
    without = simulate_chain_alarms(cfg, *place, 1)
    perfect = simulate_chain_alarms(cfg, *place, 1, {**SETTINGS, "error_ppm": 0, "rounds_before": 0})
    assert np.array_equal(without["latency_s"], perfect["latency_s"])
