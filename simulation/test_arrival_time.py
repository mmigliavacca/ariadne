import numpy as np
import pytest

from arrival_time import follow, shown_s, usual_arrival_s
from chain import Chain
from test_chain import BANDS, QUIET, network

SENT_S = np.arange(6) * 5.0 + 2
ARRIVED_S = SENT_S + 1.5
NONE = np.inf


def test_without_losses_the_device_shows_the_real_time():
    seen_s, told_s = follow(SENT_S, ARRIVED_S, np.arange(6))
    assert (seen_s[:5] == ARRIVED_S[:5]).all() and (told_s[:5] == SENT_S[1:]).all()
    assert shown_s(SENT_S, seen_s, told_s, 24) == pytest.approx(1.5)


def test_a_lost_message_counts_until_the_next_one_arrives():
    arrived_s = ARRIVED_S.copy()
    arrived_s[2] = NONE
    seen_s, told_s = follow(SENT_S, arrived_s, np.arange(6))
    assert seen_s[2] - SENT_S[2] == pytest.approx(5 + 1.5)
    assert shown_s(SENT_S, seen_s, told_s, 24) == pytest.approx(6.5)


def test_an_answer_that_comes_one_round_late_changes_nothing():
    seen_s, told_s = follow(SENT_S, ARRIVED_S, np.arange(6) - 1)
    assert shown_s(SENT_S, seen_s, told_s, 24) == pytest.approx(1.5)


def test_without_answers_the_time_shown_grows():
    seen_s, told_s = follow(SENT_S, ARRIVED_S, np.zeros(6, int))
    assert shown_s(SENT_S, seen_s, told_s, 24) == pytest.approx(24 - SENT_S[0])


def test_the_entrance_hears_everybody_at_the_time_of_the_map():
    margins, kinds = network()
    chain = Chain(QUIET, BANDS, [margins], kinds, np.ones((1, len(kinds)), bool), np.random.default_rng(0))
    for _ in range(3):
        chain.run_round(np.zeros((1, len(kinds), 1), bool), np.full((1, len(kinds), 1), NONE),
                        np.zeros((1, len(kinds), 1), bool))
    person = len(kinds) - 1
    # A relay is heard two steps away, so the last message may be one turn earlier than in the map
    assert 0 <= usual_arrival_s(chain, person)[0] - chain.arrival_s[0, person] < 0.05
    assert (chain.known_at_turn[:, 0] == 3).all()


def test_the_free_turn_has_room_for_the_map():
    margins, kinds = network()
    def round_s(chain_cfg):
        cfg = {**QUIET, "chain": {**QUIET["chain"], **chain_cfg}}
        return Chain(cfg, BANDS, [margins], kinds, np.ones((1, len(kinds)), bool), np.random.default_rng(0)).round_s[0]
    assert round_s({"map_bytes": QUIET["chain"]["back_bytes"]}) == pytest.approx(round_s({}))
    assert round_s({"map_bytes": 120}) > round_s({})
