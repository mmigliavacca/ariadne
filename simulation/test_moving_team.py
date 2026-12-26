"""Known cases for the team that walks ahead of the map."""

import numpy as np
import pytest

from moving_team import Walk, farther_relays, follow, legs, level, schedule
from turns import RelayMap, turns


@pytest.mark.parametrize("parents", [[3, 3], [2, 3], [2, 2], [0, 3]])
def test_schedule_is_the_one_of_the_protocol(parents):
    relay_map = RelayMap()
    for relay in (1, 2, 3):
        relay_map.add(relay, relay - 1)
    for k, parent in enumerate(parents):
        relay_map.add(4 + k, parent)
    assert list(schedule(3, parents)) == turns(relay_map)


def test_people_first_takes_the_same_turns_and_speaks_on_the_way_out():
    late, early = schedule(3, [2, 3]), schedule(3, [2, 3], people_first=True)
    assert sorted(late) == sorted(early)
    order = list(early)
    assert order.index(4) < order.index(3)


def test_legs_skip_relays_left_together():
    assert legs([0, 10, 20, 20, 30], 1, 1) == [2, 4]
    assert legs([0, 10, 20, 20, 30], 4, -1) == [3, 1]


def test_alarms_that_never_arrive_count():
    assert level(np.array([1.0, np.inf]), 99) == 999


class Radio:
    """Links that depend on the distance alone: perfect up to 45 m."""

    sigma_db = 0.0
    grid_m = np.arange(0, 2000, 10.0)

    class route:
        step_m = 10.0

    def __init__(self):
        self.radio = {"spreading_factor": 7, "bandwidth_hz": 812e3, "modulation": "lora"}

    def fading_db(self, node, count):
        return np.zeros(count)

    def mean_margin_db(self, from_m, to_m, worn_ends=0):
        distance_m = np.abs(np.asarray(to_m, float) - from_m)
        return np.where(distance_m <= 45, 100 - distance_m, -200.0)


@pytest.fixture
def cfg():
    return {"person_gap_m": 0, "walking_speed_m_per_s": 1.0, "shadow_m": 5, "body_loss_db": 0, "body_sigma_db": 0,
            "reference": {"rule": {"margin_db": 10}}, "rice_k_fixed_db": 60, "rice_k_moving_db": 60, "alarm_limit_s": 30, "pause_s": 0.002,
            "chain": {"out_bytes": 58, "back_bytes": 120, "map_bytes": 120}}


TODAY = {"better_db": 6, "for_rounds": 3}
RELAYS_M = np.arange(12) * 40.0


def walk(cfg, monkeypatch, rule, scenario, start=5, relays_m=RELAYS_M):
    monkeypatch.setattr("moving_team.turn_time_s", lambda cfg, radios, size: size * 0.0003)
    return follow(cfg, scenario, rule, [Radio()], relays_m, start, np.random.default_rng(1))


@pytest.mark.parametrize("scenario", [{"people": 2}, {"people": 2, "places": True}, {"people": 2, "back": True}])
@pytest.mark.parametrize("rule", [TODAY, {**TODAY, "ahead": 1}, {**TODAY, "people_first": True}])
def test_perfect_links_deliver_everything(cfg, monkeypatch, scenario, rule):
    result = walk(cfg, monkeypatch, rule, scenario)
    assert result["due"] == len(result["latency_s"]) > 0
    assert max(result["latency_s"]) < 3 * result["round_s"]


def test_one_ahead_makes_a_late_map_harmless(cfg, monkeypatch):
    slow = {"better_db": 6, "for_rounds": 10}
    late = walk(cfg, monkeypatch, slow, {"people": 2})
    ahead = walk(cfg, monkeypatch, {**slow, "ahead": 1}, {"people": 2})
    assert late["behind"] > 0.1
    assert ahead["in_round"] == ahead["due"]


def test_new_relay_takes_the_people(cfg, monkeypatch):
    monkeypatch.setattr("moving_team.turn_time_s", lambda cfg, radios, size: 0.02)
    team = Walk(cfg, {"people": 2, "places": True}, {**TODAY, "with_new_relay": True}, [Radio()],
                RELAYS_M, 5, np.random.default_rng(1))
    team.round, team.pending = 7, (7, "add", None, 6)
    team.change_map()
    assert list(team.near) == [6, 6] and team.last == 6


@pytest.mark.parametrize("heard_db, wanted", [
    ([0, 5, 30, 25, 0], 3),  # both well: the farther one, although the other is better
    ([0, 5, 30, 8, 0], None),  # only one well: stay
    ([0, 25, 5, 8, 0], 1),  # better by 6 dB, on the way out
    ([0, 25, 22, 8, 0], None),  # both well, and already on the farther one
])
def test_farther_of_the_two_heard_best(cfg, monkeypatch, heard_db, wanted):
    monkeypatch.setattr("moving_team.turn_time_s", lambda cfg, radios, size: 0.02)
    team = Walk(cfg, {"people": 1}, {"better_db": 6, "for_rounds": 1, "farther_of_two": True}, [Radio()],
                RELAYS_M[:5], 2, np.random.default_rng(1))
    team.info[0, 0], team.reports = 0, {0: np.array([heard_db], float)}
    team.change_map()
    assert (team.pending and team.pending[3]) == wanted


def test_somebody_who_hears_no_relay_well_goes_with_the_farthest_of_the_others():
    heard = {0: np.array([0, 3, 5.0]), 1: np.array([12, 11, 5.0]), 2: np.array([30, 8, 5.0])}
    assert farther_relays(heard, 10) == {0: 1, 1: 1, 2: 0}
    assert farther_relays({0: heard[0]}, 10) == {0: 2}
