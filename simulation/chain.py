"""Alarms and lost relays over the scheduled relay chain, with the links of mesh.py.

The turns are those of turns.py. One node transmits at a time, so there are no collisions.
See docs/plans/relay-chain-simulation.md.
"""

import sys
from pathlib import Path

import numpy as np

from clock import Clocks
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


def airtime_per_round_s(cfg, radio, order):
    """Airtime of every node in a round, from the turns of one map. A node with c branches sends 1 + c times.

    Its first message goes out if it has a branch. All the others come back, see messages.kinds.
    """
    messages = np.bincount(order)
    out_s, back_s = (packet_airtime_s(cfg, radio, cfg["chain"][k]) for k in ("out_bytes", "back_bytes"))
    return messages * back_s - (messages > 1) * (back_s - out_s)


def round_period_s(cfg, radios, order, turns_s):
    """Time from the start of a round to the next one. After the turns, the network may have to wait.

    shortest_round_s in cfg["chain"] is a fixed minimum. airtime_share is the share of the time that no
    node may exceed on a radio with a duty cycle limit: every node works out the wait from the map.
    """
    limits = [turns_s, cfg["chain"].get("shortest_round_s", 0)]
    if "airtime_share" in cfg["chain"]:
        limits += [airtime_per_round_s(cfg, r, order).max() / cfg["chain"]["airtime_share"]
                   for r in radios if r["duty_limit"]]
    return max(limits)


def attach_people(best_db, relays, needed_db, parents=None):
    """Map of one trial: each person after the relay or person they hear best.

    parents[k] is the relay before relay k. Without it, the relays are in a line.
    """
    relay_map = RelayMap()
    for node in range(1, relays):
        relay_map.add(node, node - 1 if parents is None else parents[node])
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

    def __init__(self, cfg, bands, margins, kinds, alive, rng, parents=None, clocks=None, maps=None):
        self.cfg, self.margins, self.alive, self.rng = cfg, margins, alive, rng
        self.news_rounds = cfg["chain"].get("news_rounds", NEWS_ROUNDS)
        self.trials, self.n = alive.shape
        self.rows = np.arange(self.trials)
        self.relays = int(np.sum(kinds == RELAY))
        best = np.max(margins, axis=0)
        maps = maps or [attach_people(best[t], self.relays, cfg["reference"]["rule"]["margin_db"], parents)
                for t in range(self.trials)]
        self.maps = maps
        self.order = np.array([turns(m) for m in maps])
        out = np.zeros(self.order.shape, bool)
        for t, order in enumerate(self.order):
            out[t, np.unique(order, return_index=True)[1]] = np.bincount(order) > 1  # somebody comes after it
        radios = [b.radio for b in bands]
        out_s, back_s = (turn_time_s(cfg, radios, cfg["chain"][k]) for k in ("out_bytes", "back_bytes"))
        length_s = np.where(out, out_s, back_s)
        self.out = out
        self.ends_s = np.cumsum(length_s, axis=1)
        self.starts_s = self.ends_s - length_s
        # The free turn has room for the whole map
        turns_s = self.ends_s[:, -1] + turn_time_s(cfg, radios, cfg["chain"].get("map_bytes", cfg["chain"]["back_bytes"]))
        self.round_s = np.array([round_period_s(cfg, radios, order, t) for order, t in zip(self.order, turns_s)])
        self.largest_duty = max((airtime_per_round_s(cfg, r, order).max() / period
                                 for r in radios if r["duty_limit"] for order, period in zip(self.order, self.round_s)),
                                default=0.0)
        self.moving = kinds == WORN
        self.news = np.zeros((self.trials, self.n), int)  # latest round of the base known to each node
        self.table = self.news.copy()  # the same, if only the messages out carried the news
        self.round = 0
        self.clocks = clocks  # None: every node keeps perfect time
        self.listening = None  # None: every node listens all the time. Otherwise see listening.py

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
        self.news[:, 0] = self.table[:, 0] = self.round
        self.arrival_s = np.full((trials, n), np.inf)  # when the base first heard of each node in this round
        self.arrival_s[:, 0] = 0
        begin_s = (self.round - 1) * self.round_s
        clash = np.zeros(trials, bool)
        # What each node knows in its own turn: news in any message, and answers carried only by the messages out
        self.known_at_turn = np.zeros((2, trials, n), int)
        for turn in range(self.order.shape[1]):
            sender, end_s = self.order[:, turn], self.ends_s[:, turn]
            self.known_at_turn[:, rows, sender] = self.news[rows, sender], self.table[rows, sender]
            awake = self.round - self.news[rows, sender] < self.news_rounds
            sending = awake & self.alive[rows, sender]
            own = raised_s[rows, sender] <= self.starts_s[:, turn][:, None]  # an alarm raised before this turn
            alarms[rows, sender] |= own & sending[:, None]
            fail = np.ones((trials, n), np.float32)
            to_person = self.moving[None, :] | self.moving[sender][:, None]
            for margin, faded in zip(self.margins, fixed):
                quick = margin[rows, sender] + rice_db(self.rng, (trials, n), self.cfg["rice_k_moving_db"])
                fail *= 1 - packet_success(np.where(to_person, quick, faded[rows, sender]).astype(np.float64))
            heard = (self.rng.random((trials, n)) > fail) & sending[:, None] & self.alive
            heard[rows, sender] = False
            start_s = begin_s + self.starts_s[:, turn]
            if self.listening:
                heard &= self.listening.awake(self, turn, start_s)
            if self.clocks:
                heard, clash = self.keep_time(turn, start_s, sending, heard, clash)
            if self.listening:
                self.listening.note(sender, heard)
            self.news = np.where(heard, np.maximum(self.news, self.news[rows, sender][:, None]), self.news)
            for state, times in ((alarms, learnt_s), (confirmed, confirmed_s)):
                new = heard[:, :, None] & state[rows, sender][:, None, :] & ~state
                state |= new
                times[new] = np.broadcast_to(end_s[:, None, None], new.shape)[new]
            presence |= np.where(heard[:, :, None], presence[rows, sender][:, None, :], np.uint64(0))
            told = heard & self.out[:, turn][:, None]  # only the messages out carry the list
            self.table = np.where(told, np.maximum(self.table, self.table[rows, sender][:, None]), self.table)
            arrived = (presence[:, 0][:, np.arange(n) // 64] & bit > 0) & np.isinf(self.arrival_s)
            self.arrival_s[arrived] = np.broadcast_to(end_s[:, None], arrived.shape)[arrived]
        return learnt_s, confirmed_s, presence[:, 0][:, np.arange(n) // 64] & bit > 0


    def keep_time(self, turn, start_s, sending, heard, clash):
        """Drop the messages that overlap, and set the clocks from the others.

        clash: trials where this message overlaps the previous one. Both are lost for everyone, a
        pessimistic rule. Returns what is still heard, and the trials where this message overlaps the next one.
        """
        rows, clocks = self.rows, self.clocks
        sender = self.order[:, turn]
        clash_next = np.zeros_like(clash)
        if turn + 1 < self.order.shape[1]:
            following = self.order[:, turn + 1]
            follows = (self.round - self.news[rows, following] < self.news_rounds) & self.alive[rows, following] & sending
            next_start_s = start_s + self.starts_s[:, turn + 1] - self.starts_s[:, turn]
            gap_s = clocks.gap_s(sender, start_s, following, next_start_s, self.cfg["traffic"]["turnaround_s"])
            clash_next = follows & (gap_s < clocks.settings["switch_s"])
            clocks.smallest_gap_s = min(clocks.smallest_gap_s, gap_s[follows].min(initial=np.inf))
        heard = heard & ~(clash | clash_next)[:, None]
        clocks.sent += int(sending.sum())
        clocks.clashes += int(clash_next.sum())
        clocks.hear(sender, start_s, heard, self.news <= self.news[rows, sender][:, None],
                    self.round - self.news < self.news_rounds)
        return heard, clash_next


def lose(alive, relays, count, rng):
    """Consecutive relays lost in each trial. Returns the first one, or 0."""
    if not count or relays <= count:
        return np.zeros(len(alive), int)
    first = rng.integers(1, relays - count + 1, size=len(alive))
    for k in range(count):
        alive[np.arange(len(alive)), first + k] = False
    return first


def network_after_loss(cfg, bands, route, relays_m, next_m, team, trials, lost, stream):
    """Links and working nodes of every trial. stream separates the draws of different uses."""
    rng = np.random.default_rng([route.seed, stream])
    nodes_m, kinds, margins = team_in_tunnel(cfg, bands, route, relays_m, next_m, team, trials, rng)
    alive = np.ones((trials, len(kinds)), bool)
    first = lose(alive, len(relays_m), lost, rng)
    return rng, nodes_m, kinds, margins, alive, first


def simulate_chain_alarms(cfg, bands, route, relays_m, next_m, team, trials, lost, clock=None):
    """The scenario of mesh.simulate_alarms, with the same draws for links, losses and alarms.

    clock: settings of the clocks, whose draws are separate from the others.
    """
    rng, _, kinds, margins, alive, _ = network_after_loss(cfg, bands, route, relays_m, next_m, team, trials, lost, 4)
    if clock is None:
        return follow_alarms(cfg, bands, margins, kinds, alive, team, rng)
    clocks = Clocks(clock, alive.shape, np.random.default_rng([route.seed, 9]))
    result = follow_alarms(cfg, bands, margins, kinds, alive, team, rng, None, clocks, clock["rounds_before"])
    return {**result, "sent": clocks.sent, "clashes": clocks.clashes,
            "smallest_gap_s": float(clocks.smallest_gap_s), "largest_offset_s": float(clocks.largest_offset_s)}


def draw_alarms(cfg, bands, margins, kinds, alive, team, rng, parents=None, clocks=None):
    """The chain, the people who raise an alarm in each trial, the nodes with a path, and the time in the round."""
    trials, n = alive.shape
    relays = int(np.sum(kinds == RELAY))
    order = np.argsort(rng.random((trials, n - relays)), axis=1)[:, :team["alarms"]] + relays
    path = connected(margins, alive, np.zeros(trials, int), 0)
    chain = Chain(cfg, bands, margins, kinds, alive, rng, parents, clocks)
    return chain, order, path, rng.random(trials) * chain.round_s


def follow_alarms(cfg, bands, margins, kinds, alive, team, rng, parents=None, clocks=None, rounds_before=0):
    """Alarms from random people at a random time, followed until the time limit.

    rounds_before: rounds without alarms that come first, so that clocks have time to drift.
    """
    trials, n = alive.shape
    chain, order, path, wait_s = draw_alarms(cfg, bands, margins, kinds, alive, team, rng, parents, clocks)
    rows = np.arange(trials)
    count = order.shape[1]
    raised_s = np.full((trials, n, count), np.inf)
    for a in range(count):
        raised_s[rows, order[:, a], a] = wait_s
    alarms, confirmed = np.zeros((2, trials, n, count), bool)
    at_node, back_at_node = np.full((2, trials, n, count), np.inf)
    limit_s = cfg["alarm_limit_s"]
    for _ in range(rounds_before):
        chain.run_round(alarms, np.full_like(raised_s, np.inf), confirmed)
    for number in range(int(limit_s / chain.round_s.min()) + 2):
        start = number * chain.round_s - wait_s
        learnt, known, _ = chain.run_round(alarms, raised_s - number * chain.round_s[:, None, None], confirmed)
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
            "round_s": float(chain.round_s.max()), "turns": chain.order.shape[1], "largest_duty": chain.largest_duty}


def clear_stretches(nodes_m, kinds):
    """clear[i, j]: relays one or two steps apart with nobody near them or between them.

    A person is known only by the closest relay.
    """
    relays_m, people_m = nodes_m[kinds == RELAY], nodes_m[kinds == WORN]
    closest = np.abs(people_m[:, None] - relays_m).argmin(1)
    i, j = np.indices((len(relays_m), len(relays_m)))
    between = (closest >= np.minimum(i, j)[..., None]) & (closest <= np.maximum(i, j)[..., None])
    return (np.abs(i - j) <= 2) & (i != j) & ~between.any(2)


def simulate_presence(cfg, bands, route, relays_m, next_m, team, trials, lost, rounds):
    """What the base reports about silent relays, for lost relays and for working ones.

    Each rule gives a list of [reports about working relays, round of the first report about the
    lost relay in each trial]. "silent k": an online relay is one or two steps away, for k rounds.
    "offline x dB": the same for report_rounds, and that relay measured it at x dB or more with
    nobody near. "to check x dB": reported by silence, but not offline by that rule.
    """
    rng, nodes_m, kinds, margins, alive, first = network_after_loss(
        cfg, bands, route, relays_m, next_m, team, trials, lost, 6)
    n, relays = len(kinds), len(relays_m)
    rows = np.arange(trials)
    chain = Chain(cfg, bands, margins, kinds, alive, rng)
    settings = cfg["chain"]
    signal_db = np.max(margins, axis=0)[:, :relays, :relays]
    clear = clear_stretches(nodes_m, kinds)
    steps = np.abs(np.subtract.outer(np.arange(relays), np.arange(relays)))
    evidence = {"silent": np.broadcast_to((steps > 0) & (steps <= 2), signal_db.shape)}
    for x in settings["offline_signal_db"]:
        evidence[x] = clear & (signal_db >= x)
    streak = {key: np.zeros((trials, relays), int) for key in evidence}
    names = [f"silent {k}" for k in range(1, settings["longest_streak"] + 1)]
    names += [f"{kind} {x} dB" for x in settings["offline_signal_db"] for kind in ("offline", "to check")]
    before = {name: np.zeros((trials, relays), bool) for name in names}
    false_reports = dict.fromkeys(names, 0)
    found = {name: np.full(trials, np.inf) for name in names}
    none = np.zeros((trials, n, 1), bool)
    statuses = np.zeros(2, int)
    needed = settings["report_rounds"]
    for number in range(1, rounds + 1):
        bits = chain.run_round(none, np.full((trials, n, 1), np.inf), none)[2]
        online = bits[:, :relays]
        for key, links in evidence.items():
            seen = (links & online[:, None, :]).any(2)
            streak[key] = np.where(online, 0, streak[key] + seen)
        now = {f"silent {k}": streak["silent"] >= k for k in range(1, settings["longest_streak"] + 1)}
        for x in settings["offline_signal_db"]:
            now[f"offline {x} dB"] = streak[x] >= needed
            now[f"to check {x} dB"] = (streak["silent"] >= needed) & (streak[x] < needed)
        for name, state in now.items():
            false_reports[name] += int((state & ~before[name] & alive[:, :relays]).sum())
            before[name] = state
            if lost:
                found[name][state[rows, first] & np.isinf(found[name])] = number
        statuses += int(bits[:, relays:].sum()), bits[:, relays:].size
    return {"rules": {name: [false_reports[name], found[name].tolist() if lost else []] for name in names},
            "observed_s": float(rounds * chain.round_s.sum()), "round_s": float(chain.round_s.max()),
            "status_received": statuses.tolist()}
