"""Nodes that listen only in some turns: what it costs in lost messages, and what it saves.

Each rule meets the same networks, fading, lost relays and alarms. A relay stops working in the round in
which the alarms are raised. See docs/plans/listening.md.
"""

import argparse
import json
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from battery import average_power_w
from chain import Chain, airtime_per_round_s, attach_people, network_after_loss
from clock import Clocks
from mesh import connected
from record import run_record
from run import load
from run_chain import groups, tunnel
from turns import NEWS_ROUNDS

FAR = 99


def distances(relay_map, n):
    """Steps in the map between any two nodes."""
    steps = np.full((n, n), FAR)
    np.fill_diagonal(steps, 0)
    order = [0]
    for node in order:
        for child in relay_map.children[node]:
            steps[child, order] = steps[order, child] = steps[node, order] + 1
            order.append(child)
    return steps


class Listening:
    """Who listens in each turn.

    rule["steps"]: a node listens in the turns of the nodes at most so many steps away in the map.
    rule["when_missing"]: it listens all the time in the round after one in which it did not hear a node
    next to it in the map. rule["near_people"]: relays at most so many steps from a person, the people and
    the entrance always listen all the time.
    Whoever has no news for 3 rounds listens all the time, with any rule.
    """

    def __init__(self, rule, chain, relays, guard_s):
        self.rule, self.guard_s = rule, guard_s
        steps = np.stack([distances(m, chain.n) for m in chain.maps])
        self.expected = steps <= rule["steps"]
        self.next_to = steps == 1
        self.always = np.zeros((chain.trials, chain.n), bool)
        if "near_people" in rule:
            self.always = steps[:, :, relays:].min(2) <= rule["near_people"]
            self.always[:, 0] = True
        self.all_time = np.ones_like(self.always)  # when the network starts
        self.heard_from = np.zeros_like(steps, bool)
        self.listened_s = np.zeros(self.always.shape)

    def awake(self, chain, turn, start_s):
        rows, sender = chain.rows, chain.order[:, turn]
        everything = self.always | self.all_time | (chain.round - chain.news >= NEWS_ROUNDS)
        some = self.expected[rows, :, sender]
        length_s = (chain.ends_s - chain.starts_s)[:, turn][:, None]
        # The turn already includes the pause. Who sleeps wakes up before the turn, and waits after it
        window_s = length_s + 2 * self.guard_s - chain.cfg["traffic"]["turnaround_s"]
        spent_s = np.where(everything, length_s, np.where(some, window_s, 0))
        spent_s[rows, sender] = 0
        self.listened_s += spent_s
        if chain.clocks:
            late_s = chain.clocks.late_s(start_s)
            some = some & (np.abs(late_s - late_s[rows, sender][:, None]) <= self.guard_s)
        return everything | some

    def note(self, sender, heard):
        rows = np.arange(len(sender))
        self.heard_from[rows, :, sender] |= heard

    def end_round(self, chain):
        """What every node decides for the next round, from what it heard. Returns the time spent listening."""
        # Everybody listens in the free turn, when somebody may ask to enter
        self.listened_s += (chain.round_s - chain.ends_s[:, -1])[:, None] + 2 * self.guard_s
        self.all_time = (self.next_to & ~self.heard_from).any(2) & bool(self.rule.get("when_missing"))
        self.heard_from[:] = False
        listened_s, self.listened_s = self.listened_s, np.zeros_like(self.listened_s)
        return listened_s


def late_map(relay_map, relays, behind):
    """The map before the team walked past some relays: people follow a relay closer to the entrance.

    With a negative number they follow a relay beyond their own, or the last one.
    """
    for person in [p for p in relay_map.parent if p >= relays]:
        after = relay_map.parent[person]
        if after < relays:
            relay_map.move([person], min(max(after - behind, 0), relays - 1))
    return relay_map


def farther_of_two(relay_map, relays, best_db, needed_db):
    """People follow the farther of the two relays they hear best, if they hear both well."""
    for person in [p for p in relay_map.parent if p >= relays]:
        two = np.argsort(best_db[person, :relays])[-2:]
        if relay_map.parent[person] < relays and best_db[person, two].min() >= needed_db:
            relay_map.move([person], int(two.max()))
    return relay_map


def follow(job):
    cfg, name, candidate, seed = job
    scenario = cfg["listening_scenarios"][name]
    bands, route, relays_m, next_m, team, _ = tunnel(cfg, scenario, candidate, seed)
    trials, before, after = (cfg["listening"][k] for k in ("trials", "rounds_before", "rounds_after"))
    relays, clock = len(relays_m), {**cfg["listening"]["clock"], **scenario.get("clock", {})}
    rows = []
    for option, rule in cfg["listening_options"].items():
        rng, _, kinds, margins, alive, _ = network_after_loss(
            cfg, bands, route, relays_m, next_m, team, trials, scenario["lost"], 15)
        best = np.max(margins, axis=0)
        n = len(kinds)
        needed_db = cfg["reference"]["rule"]["margin_db"]
        maps = [late_map(attach_people(best[t], relays, needed_db), relays, scenario.get("map_behind", 0))
                for t in range(trials)]
        if scenario.get("farther_of_two"):
            maps = [farther_of_two(m, relays, best[t], needed_db) for t, m in enumerate(maps)]
        clocks = Clocks(clock, alive.shape, np.random.default_rng([route.seed, 16]))
        chain = Chain(cfg, bands, margins, kinds, np.ones_like(alive), rng, clocks=clocks, maps=maps)
        if rule:
            chain.listening = Listening(rule, chain, relays, clock["listen_early_s"])
        path = connected(margins, alive, np.zeros(trials, int), 0)
        t = np.arange(trials)
        who = np.argsort(rng.random((trials, n - relays)), axis=1)[:, :team["alarms"]] + relays
        press_s = rng.random(trials) * chain.round_s
        count = who.shape[1]
        raised = np.full((trials, n, count), np.inf)
        for a in range(count):
            raised[t, who[:, a], a] = press_s
        alarms, confirmed = np.zeros((2, trials, n, count), bool)
        alarm_s = np.full((trials, count), np.inf)
        received = np.zeros((2, 2), int)  # presence of people: stable network and after the loss, received and due
        listened_s = np.zeros((2, trials, n))
        unheard, false_reports, silent = np.zeros((trials, n), int), 0, 0
        for r in range(before + after):
            lost = r >= before
            if r == before:
                chain.alive = alive
            late = raised - (r - before) * chain.round_s[:, None, None] if lost else np.full_like(raised, np.inf)
            learnt, _, presence = chain.run_round(alarms, late, confirmed)
            confirmed[:, 0] = alarms[:, 0]
            new = np.isfinite(learnt[:, 0]) & (learnt[:, 0] >= 0) & np.isinf(alarm_s)
            alarm_s[new] = (learnt[:, 0] + (r - before) * chain.round_s[:, None])[new]
            spent_s = chain.listening.end_round(chain) if rule else np.repeat(chain.round_s[:, None], n, 1)
            if r < before // 2:
                continue  # the clocks and the listening settle
            listened_s[int(lost)] += spent_s / (after if lost else before - before // 2)
            due = path[:, relays:]
            received[int(lost)] += int((presence[:, relays:] & due).sum()), int(due.sum())
            if lost:
                unheard = np.where(presence, 0, unheard + 1)
                false_reports += int(((unheard == NEWS_ROUNDS) & path)[:, :relays].sum())
                silent += int((path & (chain.round - chain.news >= NEWS_ROUNDS)).sum())
        with_path = path[t[:, None], who]
        radio = bands[0].radio
        sending_s = np.array([airtime_per_round_s(cfg, radio, order) for order in chain.order])
        power_w = [[average_power_w({**cfg, **cfg["battery"]}, [radio], [sending_s], s, chain.round_s[:, None], extras)
                    for extras in (cfg["battery"]["relay_extras"], cfg["battery"]["worn_extras"])] for s in listened_s]
        rows.append({
            "scenario": name, "candidate": candidate, "option": option, "seed": seed, "relays": relays - 1,
            "latency_s": (alarm_s - press_s[:, None])[with_path].tolist(), "received": received.tolist(),
            "false_reports": false_reports, "observed_s": float(after * chain.round_s.sum()),
            "silent": silent, "node_rounds": int(path.sum()) * after,
            "relay_w": [w[0][:, 1:relays].tolist() for w in power_w],
            "worn_w": [w[1][:, relays:].tolist() for w in power_w],
            "alive": alive[:, 1:relays].tolist(), "largest_offset_s": float(clocks.largest_offset_s)})
    return rows


def summarise(cfg, rows):
    def share(some, phase):
        return 100 * sum(r["received"][phase][0] for r in some) / max(sum(r["received"][phase][1] for r in some), 1)
    cell_wh = cfg["battery"]["cells_wh"]["old, cold"]
    print("\nalarms with a path | in 30 s | latency s: median, 99 %, max | statuses in their round: stable, after the "
          "loss, worst tunnel | working relays reported silent in 8 h | rounds without news | hours with an old cold "
          "cell: relay median and lowest 1 %, stable, then after the loss, worn lowest 1 %")
    for (name, option), some in groups(rows, "scenario", "option").items():
        latency = np.concatenate([r["latency_s"] for r in some])
        shown = np.where(np.isinf(latency), 999, latency)
        worst = min(share([r], 1) for r in some if r["received"][1][1])
        hours = [np.concatenate([cell_wh / np.array(r["relay_w"][k])[np.array(r["alive"])] for r in some]) for k in (0, 1)]
        worn = np.concatenate([cell_wh / np.array(r["worn_w"][0]).ravel() for r in some])
        print(f"{name:44} {option:44} {len(latency):5d} | {100 * np.mean(latency <= cfg['alarm_limit_s']):6.2f} % | "
              + " ".join(f"{np.percentile(shown, q, method='higher'):6.2f}" for q in (50, 99, 100))
              + f" | {share(some, 0):6.2f} {share(some, 1):6.2f} {worst:6.2f} % | "
              f"{sum(r['false_reports'] for r in some) / (sum(r['observed_s'] for r in some) / 28800):6.1f} | "
              f"{100 * sum(r['silent'] for r in some) / sum(r['node_rounds'] for r in some):5.2f} % | "
              + " ".join(f"{np.percentile(h, 50):4.0f} {np.percentile(h, 1):4.0f}" for h in hours)
              + f" {np.percentile(worn, 1):4.0f}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("output", type=Path)
    parser.add_argument("--tunnels", type=int, help="fewer tunnels, for a trial")
    parser.add_argument("--read", action="store_true")
    args = parser.parse_args()
    cfg = load(args.config)
    cfg["traffic"] = {**cfg["traffic"], "turnaround_s": cfg["pause_s"]}
    battery = load(cfg["battery_from"])
    cfg["battery"] = {k: battery[k] for k in ("power", "cells_wh", "relay_extras", "worn_extras", "controller_power_w")}
    args.output.mkdir(parents=True, exist_ok=True)
    path = args.output / "listening.json"
    if args.read:
        return summarise(cfg, json.loads(path.read_text())["results"])
    head = run_record(cfg["run_id"])
    print(json.dumps(head))
    jobs = [(cfg, s, c, seed) for s in cfg["listening_scenarios"] for c in cfg["presence_candidates"]
            for seed in range(args.tunnels or cfg["network_seeds"])]
    with Pool() as pool:
        rows = sum(pool.imap(follow, jobs, chunksize=1), [])
    path.write_text(json.dumps({**head, "results": rows}))
    summarise(cfg, rows)


if __name__ == "__main__":
    main()
