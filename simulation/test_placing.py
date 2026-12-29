"""Known cases for a person who places relays with only what the devices have heard."""

import numpy as np
import pytest

from chain import turn_time_s
from mesh import place_relays
from placing import GO, PLACE, READY, Tunnel, follow, round_length_s, signal
from run import load, setup
from turns import BASE, PEOPLE, RelayMap, turns

CASE = {"carried": "chest", "limit_db": 10, "average_s": 5}


@pytest.fixture
def cfg():
    cfg = load("simulation/placing.json")
    cfg["traffic"] = {**cfg["traffic"], "turnaround_s": cfg["pause_s"]}
    return {**cfg, "length_m": 1000}


def times(cfg, band):
    return [turn_time_s(cfg, [band.radio], cfg["chain"][k]) for k in ("out_bytes", "back_bytes")]


def test_the_three_levels():
    assert [signal(db, 10, 6) for db in (20, 16, 15.9, 10, 9.9)] == [GO, GO, READY, READY, PLACE]


def test_round_is_the_one_of_the_turns():
    relay_map = RelayMap()
    for relay in range(1, 6):
        relay_map.add(relay, relay - 1 if relay > 1 else BASE)
    for person in PEOPLE[:4]:
        relay_map.add(person, 5)
    order = turns(relay_map)
    first = [n for n in dict.fromkeys(order) if relay_map.children[n]]
    # one more message back is the free turn
    assert round_length_s(5, 4, 1.0, 10.0) == len(first) * 1.0 + (len(order) - len(first) + 1) * 10.0


def test_a_relay_left_in_a_place_hears_what_place_relays_expects(cfg):
    route, bands = setup(cfg, {}, cfg["candidate"], 3)
    relays_m, weak = place_relays(cfg, bands, route)
    tunnel = Tunnel(cfg, bands[0], route, np.random.default_rng(0))
    for relay_m in relays_m[1:]:
        cell = int(relay_m // route.step_m)
        assert weak or min(tunnel.spot(cell)) >= 10
        tunnel.leave(cell)


def test_without_fading_or_bodies_every_first_spot_is_green(cfg):
    quiet = {**cfg, "fading_sigma_db": {"915": 0, "2450": 0}, "body_loss_db": 0, "body_sigma_db": 0,
             "rice_k_fixed_db": 60, "rice_k_moving_db": 60, "carried": {"chest": {"behind_the_body": True, "correction_db": 0}}}
    route, bands = setup(quiet, {"corners_per_km": 0}, quiet["candidate"], 1)
    rows, deaf, _ = follow(quiet, bands[0], route, {**CASE, "limit_db": 16}, *times(quiet, bands[0]))
    assert rows and deaf == 0
    assert all(r["tries"] == 1 and not r["one_link"] for r in rows)


def test_same_seed_same_walk(cfg):
    walks = []
    for _ in range(2):
        route, bands = setup(cfg, {}, cfg["candidate"], 2)
        walks.append(follow(cfg, bands[0], route, CASE, *times(cfg, bands[0])))
    assert walks[0] == walks[1]


def test_nobody_goes_back_past_the_last_relay(cfg):
    route, bands = setup(cfg, {"corners_per_km": 5}, cfg["candidate"], 4)
    rows, _, _ = follow(cfg, bands[0], route, CASE, *times(cfg, bands[0]))
    places = [r["at_m"] for r in rows]
    assert places == sorted(places)
