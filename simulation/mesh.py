"""Relays placed along a random tunnel, and alarms that travel over them by synchronous flooding.

Distances are along the route. Everything random comes from the seed of the tunnel, so every
candidate meets the same corners, the same fading draws and the same alarm times.
"""

import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

from propagation import DB_PER_NEPER_POWER, Tunnel

sys.path.insert(0, str(Path(__file__).parents[1] / "analysis"))
from link_budget import DIPOLE_GAIN_DBI, airtime_s, interpolate_log  # noqa: E402

RELAY, WORN = 0, 1


@lru_cache
def _tables(path):
    with open(path) as file:
        return json.load(file)["tables"]


def rough_table(path, frequency_hz, section_m):
    """Loss against roughness for one tunnel section and frequency, made by simulation/rock.py."""
    for table in _tables(path):
        if table["section_m"] == list(section_m) and abs(table["frequency_mhz"] * 1e6 - frequency_hz) < 10e6:
            return table
    raise ValueError(f"no rough wall table for {section_m} m at {frequency_hz / 1e6} MHz in {path}")


class Route:
    """One random tunnel: corners, and how far its walls differ from the average model."""

    def __init__(self, cfg, scenario, seed):
        self.cfg, self.scenario, self.seed = cfg, scenario, seed
        self.step_m, self.length_m = cfg["step_m"], cfg["length_m"]
        rng = np.random.default_rng([seed, 1])
        count = round(scenario["corners_per_km"] * self.length_m / 1000)
        places = np.arange(4, self.length_m // self.step_m - 4)
        self.corners_m = np.sort(rng.choice(places, count, replace=False)) * float(self.step_m)
        self.corner_sites = rng.integers(len(cfg["corner_loss_db"]), size=count)
        self.wall_draws = rng.standard_normal(2)
        self.roughness_draw = rng.standard_normal()
        self.factors = {}

    def corner_factors(self, frequency_hz):
        """How much a corner loses less when it is near, and the loss from far away at each measured site."""
        if frequency_hz not in self.factors:
            def at(values):
                return interpolate_log(frequency_hz, dict(zip(("915", "2450"), values)))
            self.factors[frequency_hz] = (at(self.cfg["corner_reduction_10m"]),
                                          [at(site) for site in self.cfg["corner_loss_db"]])
        return self.factors[frequency_hz]

    def corner_loss_db(self, frequency_hz, from_m, to_m):
        """Corners between two points, or between a point and an array of points."""
        to_m = np.asarray(to_m, float)
        total = np.zeros(np.broadcast(from_m, to_m).shape)
        near_factor, site_losses_db = self.corner_factors(frequency_hz)
        low, high = np.minimum(from_m, to_m), np.maximum(from_m, to_m)
        for corner, site in zip(self.corners_m, self.corner_sites):
            between = (low < corner) & (high > corner)
            if not between.any():
                continue
            nearest = np.minimum(np.abs(corner - from_m), np.abs(to_m - corner))
            closeness = np.log(70 / np.clip(nearest, 2, 70)) / np.log(7)
            total += between * site_losses_db[site] * (1 - near_factor * closeness)
        return total


class Band:
    """Margin above sensitivity of one radio in one tunnel."""

    def __init__(self, cfg, radio, route):
        self.cfg, self.radio, self.route = cfg, radio, route
        f = radio["frequency_hz"]
        self.group = 0 if f < 1.2e9 else 1  # 1.9 GHz and 2.4 GHz share the wall and fading draws
        walls = cfg["walls"][route.scenario["walls"]]
        spread = walls["spread_db"][self.group]
        section_m = route.scenario["section_m"]
        self.antenna_gain_db = {}
        if "loss_table" in walls:
            tunnel = Tunnel(f, *section_m)
            self.roughen(tunnel, rough_table(walls["loss_table"], f, section_m),
                         walls["roughness_m"] * np.exp(walls["roughness_spread"] * route.roughness_draw))
        else:
            tunnel = Tunnel(f, *section_m, size_factor=walls["size_factor"], tilt_deg=walls["tilt_deg"])
        tunnel.loss_np_per_m = tunnel.loss_np_per_m * 10 ** (spread * route.wall_draws[self.group] / 10)
        self.slope_db_per_m = tunnel.loss_np_per_m.min() * DB_PER_NEPER_POWER
        relay_xy = self.antenna(route.scenario["relay_position"])
        worn_xy = self.antenna("worn")
        self.grid_m = np.arange(0, cfg["max_link_m"] + route.step_m, route.step_m, dtype=float)
        distances = np.maximum(self.grid_m, 3.0)
        budget = (radio["eirp_dbm"] + route.scenario.get("extra_power_db", {}).get(radio["name"], 0)
                  + DIPOLE_GAIN_DBI - radio["sensitivity_dbm"] - cfg["device_loss_db"])
        gain = self.antenna_gain_db.get(route.scenario["relay_position"], 0.0)
        self.table = [budget - tunnel.loss_db(distances, relay_xy, relay_xy, 2 * gain),
                      budget - tunnel.loss_db(distances, relay_xy, worn_xy, gain) - cfg["worn_loss_db"],
                      budget - tunnel.loss_db(distances, worn_xy, worn_xy) - 2 * cfg["worn_loss_db"]]
        self.sigma_db = interpolate_log(f, cfg["fading_sigma_db"])

    def roughen(self, tunnel, table, roughness_m):
        """Every mode takes the extra loss of the slowest one. Near a rough wall the field is stronger."""
        self.roughness_m = float(np.clip(roughness_m, 0, table["roughness_m"][-1]))
        def at(values):  # the effect grows with the square of the roughness
            return float(np.interp(self.roughness_m**2, np.square(table["roughness_m"]), values))
        extra = at(table["loss_db_per_100m"]) - table["loss_db_per_100m"][0]
        tunnel.loss_np_per_m = tunnel.loss_np_per_m + max(extra, 0) / 100 / DB_PER_NEPER_POWER
        self.antenna_gain_db = {position: at(values) for position, values in table["antenna_gain_db"].items()}

    def antenna(self, position):
        width_m, height_m = self.route.scenario["section_m"]
        return {"wall": (0.1, 1.5), "off wall": (0.3, 1.5), "floor": (width_m / 2, 0.1),
                "centre": (width_m / 2, height_m / 2),
                "worn": (width_m * 0.4, 1.2)}[position]

    def mean_margin_db(self, from_m, to_m, worn_ends=0):
        """Without fading or people. Links longer than the table have no margin at all."""
        distance = np.abs(np.asarray(to_m, float) - from_m)
        margin = np.interp(distance, self.grid_m, self.table[worn_ends], right=-200.0)
        return margin - self.route.corner_loss_db(self.radio["frequency_hz"], from_m, to_m)

    def fading_db(self, node, count):
        """Fixed in time: depends on the place of the relay and on the place of the receiver."""
        return self.sigma_db * np.random.default_rng([self.route.seed, 2, self.group, node]).standard_normal(count)


def place_relays(cfg, bands, route):
    """Walk in and drop relays. Returns the positions and the number of links that break the rule.

    The team stops when the signal has been too low for give_up_m, and goes back to the last good place.
    """
    rule = route.scenario["rule"]
    step, last = route.step_m, int(route.length_m // route.step_m)
    window = int(cfg["max_link_m"] // step)
    positions, weak = [0], 0
    margins = []  # best band, for each node, from its own place onwards

    def margins_from(node, at):
        cells = np.arange(at, min(at + window, last) + 1)
        return np.max([b.mean_margin_db(at * step, cells * step) + b.fading_db(node, window + 1)[:len(cells)]
                       for b in bands], axis=0)

    margins.append(margins_from(0, 0))
    while len(positions) <= cfg["max_relays_placed"]:
        here = positions[-1]
        good = margins[-1] >= rule["margin_db"]
        alone = good.copy()
        if rule["hears"] == 2 and len(positions) > 1:
            previous = margins[-2][here - positions[-2]:][:len(good)]
            good[:len(previous)] &= previous >= rule["margin_db"]
            good[len(previous):] = False

        def farthest(ok):
            places = np.flatnonzero(ok)
            places = places[places > 0]
            if not len(places) or places[0] * step > cfg["give_up_m"]:
                return 0
            gaps = np.flatnonzero(np.diff(places) * step > cfg["give_up_m"])
            return places[gaps[0]] if len(gaps) else places[-1]

        advance = farthest(good)
        if advance == 0 and len(positions) > 1 and positions[-2] == here:
            # Already two relays here: go on hearing only one of them, or take one blind step
            weak += 1
            advance = farthest(alone) or 1
        if here + advance >= last:
            return np.array(positions) * float(step), weak
        positions.append(here + advance)
        margins.append(margins_from(len(positions) - 1, here + advance))
    return np.array(positions) * float(step), weak


def coverage(cfg, bands, route, relays_m, end_m):
    """Share of the places up to end_m where a worn device, behind its wearer, hears a relay."""
    places_m = np.arange(0, end_m + 1, route.step_m, dtype=float)
    best = np.full(len(places_m), -200.0)
    for band in bands:
        rng = np.random.default_rng([route.seed, 5, band.group])
        for relay_m in relays_m:
            near = np.flatnonzero(np.abs(places_m - relay_m) <= cfg["coverage_window_m"])
            margin = band.mean_margin_db(relay_m, places_m[near], 1) + band.sigma_db * rng.standard_normal(len(near))
            best[near] = np.maximum(best[near], margin - cfg["body_loss_db"])
    return float(np.mean(best >= 0))


def link_margins(cfg, bands, route, nodes_m, kinds, trials, rng):
    """Margin of every pair of nodes, for each band and trial, with people in the way."""
    n = len(nodes_m)
    relays = int(np.sum(kinds == RELAY))
    people_m = nodes_m[kinds == WORN]
    low, high = np.minimum.outer(nodes_m, nodes_m), np.maximum.outer(nodes_m, nodes_m)
    blockers = sum(((p > low) & (p < high)).astype(int) for p in people_m)
    # The device is on the chest, so the wearer blocks every link towards the entrance
    behind = (kinds == WORN)[:, None] & (nodes_m[None, :] < nodes_m[:, None])
    blockers = blockers + behind + behind.T
    body_draws = np.triu(rng.standard_normal((trials, n, n)), 1)
    body_draws += body_draws.transpose(0, 2, 1)
    body = np.maximum(blockers * cfg["body_loss_db"] + np.sqrt(blockers) * cfg["body_sigma_db"] * body_draws, 0)
    result = []
    for band in bands:
        ends = np.add.outer(kinds, kinds)
        margin = np.stack([np.choose(ends[i], [band.mean_margin_db(nodes_m[i], nodes_m, e) for e in range(3)])
                           for i in range(n)])
        margin = np.broadcast_to(margin, (trials, n, n)).copy()
        fixed = np.zeros((n, n))
        for i in range(relays):
            fades = band.fading_db(i, len(band.grid_m))
            for j in range(i + 1, relays):
                cell = int(round((nodes_m[j] - nodes_m[i]) / route.step_m))
                fixed[i, j] = fixed[j, i] = fades[cell] if cell < len(fades) else 0
        moving = np.triu(np.random.default_rng([route.seed, 3, band.group]).standard_normal((trials, n, n)), 1)
        moving += moving.transpose(0, 2, 1)
        margin += fixed + moving * band.sigma_db * (ends > 0) - body - route.scenario.get("later_loss_db", 0)
        margin[:, np.arange(n), np.arange(n)] = -200
        result.append(margin.astype(np.float32))
    return result


def packet_success(margin_db):
    """1 % of packets lost at the declared sensitivity, and a drop from 90 % to 10 % within 3 dB."""
    return 1 / (1 + np.exp(-1.5 * np.clip(margin_db, -60, 60)) / 99)


def rice_db(rng, shape, k_db):
    """Short-term fading, mean power 1. k_db is the ratio of the steady part to the changing part."""
    k = 10 ** (np.asarray(k_db, np.float32) / 10)
    a, b = rng.standard_normal((2, *shape), dtype=np.float32) / np.sqrt(2, dtype=np.float32)
    return 10 * np.log10(((np.sqrt(k) + a) ** 2 + b**2) / (k + 1) + 1e-12)


def flood(cfg, margins, sources, alive, slots, rng, worn):
    """Synchronous flooding: a node repeats a message in the next slot, then every second slot.

    sources[trial, node] is 0 for silent nodes, or the number of the message a node starts with.
    Returns the slot of the first reception and the message received (0 for none).
    """
    trials, n = sources.shape
    message = sources.astype(np.int8).copy()
    first = np.where(sources > 0, -1, 10_000)
    moving = np.logical_or.outer(worn, worn)
    k_db = np.where(moving, cfg["rice_k_moving_db"], cfg["rice_k_fixed_db"])
    now = []
    for margin in margins:
        fade = rice_db(rng, (trials, n, n), k_db)
        fade = np.triu(fade, 1) + np.triu(fade, 1).transpose(0, 2, 1)
        now.append(margin + fade)
    # Pairs that can never hear each other are skipped
    in_reach = np.any([(m > -8).any(0) for m in now], axis=0)
    for slot in range(slots):
        since = slot - first - 1
        sending = (message > 0) & alive & (since >= 0) & (since % 2 == 0) & (since < 2 * cfg["transmissions"])
        if not sending.any():
            break
        active = np.flatnonzero(sending.any(0))
        listening = np.flatnonzero(in_reach[:, active].any(1) & ((message == 0) & alive).any(0))
        draw = rng.random((trials, n), dtype=np.float32)
        if not len(listening):
            continue
        on = sending[:, active][:, None, :]
        sent = message[:, active][:, None, :]
        fail = np.ones((trials, len(listening)), np.float32)
        best_message = np.zeros((trials, len(listening)), np.int8)
        strongest = np.full((trials, len(listening)), -500, np.float32)
        for margin in now:
            level = np.where(on, margin[:, listening[:, None], active], np.float32(-200))
            top = level.max(2)
            chosen = np.take_along_axis(np.broadcast_to(sent, level.shape), level.argmax(2)[..., None], 2)[..., 0]
            power = 10 ** (level / 10)
            same = np.where(sent == chosen[..., None], power, 0).sum(2) - 10 ** (top / 10)
            other = np.where(sent != chosen[..., None], power, 0).sum(2)
            beating = same > 10 ** ((top - cfg["capture_db"]) / 10)
            useful = top - cfg["beating_loss_db"] * beating
            clean = other < 10 ** ((top - cfg["different_message_capture_db"]) / 10)
            success = np.where(clean, packet_success(useful), 0)
            better = top > strongest
            best_message = np.where(better, chosen, best_message)
            strongest = np.maximum(strongest, top)
            fail = fail * (1 - success)
        heard = np.zeros((trials, n), bool)
        heard[:, listening] = draw[:, listening] > fail
        heard &= (message == 0) & alive
        arrived = np.zeros((trials, n), np.int8)
        arrived[:, listening] = best_message
        message = np.where(heard, arrived, message)
        first = np.where(heard, slot, first)
    return first, message


def connected(margins, alive, start, threshold_db):
    """Nodes with a chain of links above the threshold from the start node, for each trial."""
    links = np.max(margins, axis=0) > threshold_db
    links &= alive[:, None, :] & alive[:, :, None]
    reached = np.zeros(alive.shape, bool)
    reached[np.arange(len(alive)), start] = True
    while True:
        new = reached | np.einsum("tij,tj->ti", links, reached)
        if (new == reached).all():
            return reached
        reached = new


def slot_time_s(cfg, radios):
    """Both bands of a dual radio share one slot, as long as the slower of the two."""
    return max(r["hop_time_s"] or airtime_s(cfg, r) + cfg["traffic"]["turnaround_s"] for r in radios)


def team_in_tunnel(cfg, bands, route, relays_m, next_m, team, trials, rng):
    """People at the far end of the network. Returns the place and kind of each node, and the margins of every link.

    The first person is at a random point between the last relay and next_m, where the next one would go.
    """
    front = relays_m[-1] + rng.random() * (next_m - relays_m[-1])
    people = np.array([front - g * team["group_gap_m"] - i * team["person_gap_m"]
                       for g in range(team["groups"]) for i in range(team["people"] // team["groups"])])
    people = np.maximum(people, 1.0)
    nodes = np.concatenate([relays_m, people])
    kinds = np.array([RELAY] * len(relays_m) + [WORN] * len(people))
    return nodes, kinds, link_margins(cfg, bands, route, nodes, kinds, trials, rng)


def simulate_alarms(cfg, bands, route, relays_m, next_m, team, trials, lost_relay):
    """Alarms raised by people at the far end of the network. One result for each trial."""
    rng = np.random.default_rng([route.seed, 4])
    _, kinds, margins = team_in_tunnel(cfg, bands, route, relays_m, next_m, team, trials, rng)
    worn, n, base = kinds == WORN, len(kinds), 0
    alive = np.ones((trials, n), bool)
    if lost_relay and len(relays_m) > 1:
        alive[np.arange(trials), rng.integers(1, len(relays_m), size=trials)] = False

    slots = len(relays_m) + 2 + 2 * (cfg["transmissions"] - 1)
    slot_s = slot_time_s(cfg, [b.radio for b in bands])
    flood_s = slots * slot_s
    # Alarming people who hear each other send one message with all their alarms
    order = np.argsort(rng.random((trials, worn.sum())), axis=1)[:, :team["alarms"]] + len(relays_m)
    sources = np.zeros((trials, n), np.int8)
    for a in range(order.shape[1]):
        start = order[:, a]
        free = sources[np.arange(trials), start] == 0
        only_people = alive & worn
        near = connected(margins, only_people, start, 0)
        for b in range(order.shape[1]):
            cell = np.arange(trials), order[:, b]
            sources[cell] = np.where(free & near[cell] & (sources[cell] == 0), a + 1, sources[cell])

    path = connected(margins, alive, np.zeros(trials, int), 0)
    wait_s = rng.random(trials) * flood_s
    at_base = np.full((trials, order.shape[1] + 1), np.inf)  # arrival time of each message
    at_team = np.full((trials, n), np.inf)  # time at which a person knows message of the first alarm
    first_alarm = sources[np.arange(trials), order[:, 0]]
    limit_s = cfg["alarm_limit_s"]
    for attempt in range(int(limit_s / (2 * flood_s)) + 1):
        begin = wait_s + attempt * 2 * flood_s
        pending = np.take_along_axis(at_base, sources.astype(int), 1)
        active = np.where((sources > 0) & np.isinf(pending), sources, 0)
        if attempt and order.shape[1] > 1:
            # After a collision, each message is sent again half of the times
            coin = rng.random((trials, order.shape[1] + 1)) < 0.5
            active = np.where(np.take_along_axis(coin, active.astype(int), 1), active, 0)
        if not (sources * np.isinf(pending)).any():
            break
        first, message = flood(cfg, margins, active, alive, slots, rng, worn)
        t = begin[:, None] + (first + 1) * slot_s
        got = message[:, base]
        rows = np.flatnonzero(got > 0)
        at_base[rows, got[rows]] = np.minimum(at_base[rows, got[rows]], t[rows, base])
        knows = (message == first_alarm[:, None]) & (message > 0)
        at_team = np.where(knows, np.minimum(at_team, t), at_team)
        # Confirmation from the base station, which repeats the alarms it knows
        reply = np.zeros((trials, n), np.int8)
        reply[:, base] = np.isfinite(at_base[:, 1:]).any(1)
        first, message = flood(cfg, margins, reply, alive, slots, rng, worn)
        knows = (message > 0) & np.isfinite(at_base[np.arange(trials), first_alarm])[:, None]
        at_team = np.where(knows, np.minimum(at_team, (begin + flood_s)[:, None] + (first + 1) * slot_s), at_team)

    alarm_message = np.take_along_axis(sources, order, 1)
    latency = np.take_along_axis(at_base, alarm_message.astype(int), 1)
    has_path = np.take_along_axis(path, order, 1)
    team_latency = np.where(path & worn, at_team, 0).max(1)

    status = np.zeros((trials, n), np.int8)
    status[np.arange(trials), order[:, 0]] = 1
    _, message = flood(cfg, margins, status, alive, slots, rng, worn)
    return {"latency_s": latency[has_path], "alarms": int(has_path.size), "with_path": int(has_path.sum()),
            "team_latency_s": team_latency[has_path[:, 0]],
            "status_received": message[:, base][has_path[:, 0]] > 0, "flood_s": flood_s}


def single_losses_survived(bands, route, relays_m, threshold_db):
    """Share of relays whose loss leaves every other relay connected to the base station."""
    n = len(relays_m)
    if n < 2:
        return 1.0
    cells = np.round(np.abs(np.subtract.outer(relays_m, relays_m)) / route.step_m).astype(int)
    best = np.full((n, n), -200.0)
    for band in bands:
        for i in range(n - 1):
            fades = np.append(band.fading_db(i, len(band.grid_m)), 0)
            margin = band.mean_margin_db(relays_m[i], relays_m[i + 1:]) + fades[
                np.minimum(cells[i, i + 1:], len(band.grid_m))]
            best[i, i + 1:] = np.maximum(best[i, i + 1:], margin)
    best = np.maximum(best, best.T)
    alive = ~np.eye(n, dtype=bool)[1:]
    reached = connected([np.broadcast_to(best, (n - 1, n, n))], alive, np.zeros(n - 1, int), threshold_db)
    return float(np.mean((reached == alive).all(1)))
