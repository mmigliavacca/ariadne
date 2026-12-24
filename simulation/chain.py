"""Alarms and lost relays over the scheduled relay chain, with the links of mesh.py.

The turns are those of turns.py. One node transmits at a time, so there are no collisions.
See docs/plans/relay-chain-simulation.md.
"""

import sys
from pathlib import Path

import numpy as np

from mesh import RELAY, WORN, connected, packet_success, rice_db, team_in_tunnel
from turns import NEWS_ROUNDS, RelayMap, turns

sys.path.insert(0, str(Path(__file__).parents[1] / "analysis"))
from link_budget import lora_airtime_s  # noqa: E402

PREAMBLE_BYTES = 12  # besides the packet, for the radios whose airtime grows with its size


def packet_airtime_s(cfg, radio, size_bytes):
    airtime = radio["airtime_s"]
    if isinstance(airtime, dict):
        return lora_airtime_s(size_bytes, *airtime["lora"])
    return airtime * (size_bytes + PREAMBLE_BYTES) / (cfg["traffic"]["packet_bytes"] + PREAMBLE_BYTES)


def turn_time_s(cfg, radios, size_bytes):
    """Both bands of a dual radio send together, so a turn lasts as long as the slower one."""
    return max(r["hop_time_s"] or packet_airtime_s(cfg, r, size_bytes) + cfg["traffic"]["turnaround_s"]
               for r in radios)


def attach_people(best_db, relays, needed_db):
    """Map of one trial: relays in a line, each person after the relay or person they hear best."""
    relay_map = RelayMap()
    for node in range(1, relays):
        relay_map.add(node, node - 1)
    waiting = set(range(relays, len(best_db)))
    while waiting:
        known = list(relay_map.parent)
        people = list(waiting)
        links = best_db[np.ix_(people, known)].copy()
        # A relay with enough margin is better than any person, who moves
        links[:, :relays] += np.where(links[:, :relays] >= needed_db, 100, 0)
        person, parent = np.unravel_index(links.argmax(), links.shape)
        relay_map.add(people[person], known[parent])
        waiting.remove(people[person])
    return relay_map


class Chain:
    """State of the network in every trial, advanced one round at a time."""

    def __init__(self, cfg, bands, margins, kinds, alive, rng):
        self.cfg, self.margins, self.alive, self.rng = cfg, margins, alive, rng
        self.trials, self.n = alive.shape
        self.rows = np.arange(self.trials)
        self.relays = int(np.sum(kinds == RELAY))
        best = np.max(margins, axis=0)
        maps = [attach_people(best[t], self.relays, cfg["reference"]["rule"]["margin_db"])
                for t in range(self.trials)]
        self.order = np.array([turns(m) for m in maps])
        first = np.zeros(self.order.shape, bool)
        for t, order in enumerate(self.order):
            first[t, np.unique(order, return_index=True)[1]] = True
        radios = [b.radio for b in bands]
        # A person at the end of a branch sends once, with data
        out_s, back_s = (turn_time_s(cfg, radios, cfg["chain"][k]) for k in ("out_bytes", "back_bytes"))
        length_s = np.where(first & (self.order < self.relays), out_s, back_s)
        self.ends_s = np.cumsum(length_s, axis=1)
        self.round_s = float(self.ends_s[:, -1].max() + back_s)  # and the free turn
        self.moving = kinds == WORN
        self.news = np.zeros((self.trials, self.n), int)  # latest round of the base known to each node
        self.round = 0
        self.alarms = None

    def run_round(self, alarms, raised_s, confirmed):
        """alarms[trial, node, alarm]: who knows what. raised_s[trial, node, alarm]: time in this round.

        Updates alarms and confirmed in place. Returns when the base learnt each alarm, when each node
        learnt anything new about it, and the presence bits known to the base.
        """
        self.round += 1
        trials, n, rows = self.trials, self.n, self.rows
        fixed = []
        for margin in self.margins:
            fade = rice_db(self.rng, (trials, n, n), self.cfg["rice_k_fixed_db"])
            fixed.append(margin + np.triu(fade, 1) + np.triu(fade, 1).transpose(0, 2, 1))
        learnt_s = np.where(alarms, -1.0, np.inf)
        bit = np.uint64(1) << np.arange(n, dtype=np.uint64) % np.uint64(64)
        presence = np.zeros((trials, n, (n + 63) // 64), np.uint64)  # one bit for each node, 64 in a word
        presence[:, np.arange(n), np.arange(n) // 64] = bit
        confirmed_s = np.where(confirmed, -1.0, np.inf)
        self.news[:, 0] = self.round
        for turn in range(self.order.shape[1]):
            sender, end_s = self.order[:, turn], self.ends_s[:, turn]
            awake = self.round - self.news[rows, sender] < NEWS_ROUNDS
            sending = awake & self.alive[rows, sender]
            own = raised_s[rows, sender] <= end_s[:, None]  # an alarm raised before this turn
            alarms[rows, sender] |= own & sending[:, None]
            fail = np.ones((trials, n), np.float32)
            to_person = self.moving[None, :] | self.moving[sender][:, None]
            for margin, faded in zip(self.margins, fixed):
                quick = margin[rows, sender] + rice_db(self.rng, (trials, n), self.cfg["rice_k_moving_db"])
                fail *= 1 - packet_success(np.where(to_person, quick, faded[rows, sender]).astype(np.float64))
            heard = (self.rng.random((trials, n)) > fail) & sending[:, None] & self.alive
            heard[rows, sender] = False
            self.news = np.where(heard, np.maximum(self.news, self.news[rows, sender][:, None]), self.news)
            for state, times in ((alarms, learnt_s), (confirmed, confirmed_s)):
                new = heard[:, :, None] & state[rows, sender][:, None, :] & ~state
                state |= new
                times[new] = np.broadcast_to(end_s[:, None, None], new.shape)[new]
            presence |= np.where(heard[:, :, None], presence[rows, sender][:, None, :], np.uint64(0))
        return learnt_s, confirmed_s, presence[:, 0][:, np.arange(n) // 64] & bit > 0


def lose(alive, relays, count, rng):
    """Consecutive relays lost in each trial. Returns the first one, or 0."""
    if not count or relays <= count:
        return np.zeros(len(alive), int)
    first = rng.integers(1, relays - count + 1, size=len(alive))
    for k in range(count):
        alive[np.arange(len(alive)), first + k] = False
    return first


def simulate_chain_alarms(cfg, bands, route, relays_m, next_m, team, trials, lost):
    """The scenario of mesh.simulate_alarms, with the same draws for links, losses and alarms."""
    rng = np.random.default_rng([route.seed, 4])
    kinds, margins = team_in_tunnel(cfg, bands, route, relays_m, next_m, team, trials, rng)
    n, relays = len(kinds), len(relays_m)
    alive = np.ones((trials, n), bool)
    lost_first = lose(alive, relays, lost, rng)
    order = np.argsort(rng.random((trials, n - relays)), axis=1)[:, :team["alarms"]] + relays
    rows = np.arange(trials)
    path = connected(margins, alive, np.zeros(trials, int), 0)
    chain = Chain(cfg, bands, margins, kinds, alive, rng)

    count = order.shape[1]
    wait_s = rng.random(trials) * chain.round_s
    raised_s = np.full((trials, n, count), np.inf)
    for a in range(count):
        raised_s[rows, order[:, a], a] = wait_s
    alarms, confirmed = np.zeros((2, trials, n, count), bool)
    at_node, back_at_node = np.full((2, trials, n, count), np.inf)
    limit_s = cfg["alarm_limit_s"]
    for number in range(int(limit_s / chain.round_s) + 2):
        start = number * chain.round_s - wait_s
        learnt, known, _ = chain.run_round(alarms, raised_s - number * chain.round_s, confirmed)
        for times, stored in ((learnt, at_node), (known, back_at_node)):
            new = np.isfinite(times) & (times >= 0) & np.isinf(stored)
            stored[new] = (times + start[:, None, None])[new]
        confirmed[:, 0] = alarms[:, 0]  # announced from the next round
        if confirmed.all():
            break
    has_path = np.take_along_axis(path, order, 1)
    latency = at_node[:, 0]
    # The team knows the first alarm from a passing message or from the confirmation
    team_s = np.minimum(at_node[:, :, 0], back_at_node[:, :, 0])
    team_s[rows, order[:, 0]] = 0
    team_latency = np.where(path & (kinds == WORN), team_s, 0).max(1)
    receipt = back_at_node[rows, order[:, 0], 0]
    return {"latency_s": latency[has_path], "alarms": int(has_path.size), "with_path": int(has_path.sum()),
            "team_latency_s": team_latency[has_path[:, 0]], "receipt_s": receipt[has_path[:, 0]],
            "round_s": chain.round_s, "turns": chain.order.shape[1], "relay_lost": lost_first[has_path[:, 0]]}


def simulate_presence(cfg, bands, route, relays_m, next_m, team, trials, lost, rounds):
    """Rounds in a row in which the base finds a relay offline, for lost relays and for working ones.

    A silent relay is offline if a node one or two steps away is online. Otherwise it is unknown.
    """
    rng = np.random.default_rng([route.seed, 6])
    kinds, margins = team_in_tunnel(cfg, bands, route, relays_m, next_m, team, trials, rng)
    n, relays = len(kinds), len(relays_m)
    alive = np.ones((trials, n), bool)
    first = lose(alive, relays, lost, rng)
    chain = Chain(cfg, bands, margins, kinds, alive, rng)
    none = np.zeros((trials, n, 1), bool)
    longest = cfg["chain"]["longest_streak"]
    streak = np.zeros((trials, relays), int)
    reported = np.zeros((trials, relays, longest + 1), bool)
    false_reports = np.zeros(longest + 1, int)
    found = np.full((trials, longest + 1), np.inf)  # round in which the lost relay is reported
    statuses = np.zeros(2, int)
    working = alive[:, :relays]
    for number in range(1, rounds + 1):
        _, _, bits = chain.run_round(none, np.full((trials, n, 1), np.inf), none)
        online = np.pad(bits[:, :relays], ((0, 0), (2, 2)))
        near = online[:, :-4] | online[:, 1:-3] | online[:, 3:-1] | online[:, 4:]
        silent = ~bits[:, :relays]
        streak = np.where(silent & near, streak + 1, np.where(silent, streak, 0))
        for k in range(1, longest + 1):
            now = streak >= k
            false_reports[k] += int((now & ~reported[:, :, k] & working).sum())
            reported[:, :, k] = now
            if lost:
                hit = now[np.arange(trials), first] & np.isinf(found[:, k])
                found[hit, k] = number
        statuses += int(bits[:, relays:].sum()), bits[:, relays:].size
    return {"false_reports": false_reports.tolist(), "observed_s": trials * rounds * chain.round_s,
            "found_after_rounds": found.tolist() if lost else [], "round_s": chain.round_s,
            "status_received": statuses.tolist()}
