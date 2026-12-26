"""How long the next relay takes to signal that it is the last, while a team collects a whole network.

Usage: python3 simulation/collecting.py simulation/collecting.json OUTPUT_DIR
With --read, print the summary of the results already in OUTPUT_DIR. See docs/plans/battery-and-collecting.md.
"""

import argparse
import json
import random
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from chain import round_period_s, turn_time_s
from messages import Change
from node import Entrance, Node, step
from record import run_record
from run import load
from turns import BASE, PEOPLE, RelayMap, turns


SETTLING_TURNS = 600  # at least three rounds of the largest network


def line(relays, people):
    """Relays in a line, with the whole team after the last one."""
    relay_map = RelayMap()
    for relay in range(1, relays + 1):
        relay_map.add(relay, relay - 1)
    for person in PEOPLE[:people]:
        relay_map.add(person, relays)
    return relay_map


class Timer:
    """Length of each turn of the entrance. The wait of the airtime rule comes after the free turn."""

    def __init__(self, cfg, radios):
        self.cfg, self.radios = cfg, radios
        self.out_s, self.back_s = (turn_time_s(cfg, radios, cfg["chain"][k]) for k in ("out_bytes", "back_bytes"))
        self.lengths_s = {}

    def turn_s(self, base):
        if base.map.version not in self.lengths_s:
            seen, lengths = set(), []
            for node in base.schedule:
                out = node not in seen and base.map.children[node]
                lengths.append(self.out_s if out else self.back_s)
                seen.add(node)
            total = sum(lengths) + self.back_s
            period = round_period_s(self.cfg, self.radios, np.array(base.schedule), total)
            self.lengths_s[base.map.version] = [*lengths, self.back_s + period - total]
        return self.lengths_s[base.map.version][base.turn]


class Retreat:
    """A line of relays, and a team standing next to the last one. Everybody hears two steps away."""

    def __init__(self, relays, people, timer, loss, rng):
        self.map, self.timer, self.loss, self.rng = line(relays, people), timer, loss, rng
        self.nodes = {n: Entrance(self.map) if n == BASE else Node(n, self.map) for n in self.map.parent}
        self.people = PEOPLE[:people]
        self.links = {n: {m for m in range(n - 2, n + 3) if m != n and 0 <= m <= relays} for n in range(relays + 1)}
        self.time_s = 0.0
        self.stand(relays)
        self.run(SETTLING_TURNS)

    def stand(self, relay):
        """The team hears this relay and the one before it, and each other."""
        self.at, near = relay, {relay, relay - 1}
        for person in self.people:
            self.nodes[person].hears_well, self.nodes[person].near = near, set(self.people) - {person}
            self.links[person] = near | set(self.people) - {person}
        for relay in range(max(self.links) + 1):
            if relay in self.links and relay not in PEOPLE:
                self.links[relay] = self.links[relay] - set(self.people) | (set(self.people) if relay in near else set())

    def turn(self):
        self.time_s += self.timer.turn_s(self.nodes[BASE])
        step(list(self.nodes.values()), self.links, lambda *_: self.rng.random() >= self.loss,
             lambda sender, receiver: receiver == self.at)

    def run(self, turns_taken):
        for _ in range(turns_taken):
            self.turn()

    def until(self, condition, limit_s=600):
        """Seconds taken, or None."""
        start_s = self.time_s
        while not condition():
            self.turn()
            if self.time_s - start_s > limit_s:
                return None
        return self.time_s - start_s

    def collect(self, relay, procedure):
        """The button is pressed on the last relay. Times until the relay before it signals, and until both agree."""
        last, before = self.nodes[relay], self.nodes[relay - 1]
        start_s = self.time_s
        removal = Change("remove", relay)
        if procedure == "two changes":
            everybody = sum(1 << k for k in range(len(self.people)))
            last.asked = Change("move", after=relay - 1, people=everybody)
            if self.until(lambda: not last.map.children[relay]) is None:
                return None
            last.asked = removal
            if self.until(lambda: relay not in before.map.parent) is None:
                return None
        else:
            last.asked = removal
            if self.until(before.is_last) is None:
                return None
        signal_s = self.time_s - start_s
        if self.until(lambda: relay not in last.map.parent) is None:  # the collected relay turns itself off
            return None
        off_s = self.time_s - start_s
        del self.nodes[relay]
        for links in self.links.values():
            links.discard(relay)
        if self.until(lambda: all(n.map.version == self.nodes[BASE].map.version for n in self.nodes.values())) is None:
            return None
        self.stand(relay - 1)
        ready_s = self.until(before.can_be_collected)
        return {"signal_s": signal_s, "off_s": off_s, "ready_after_arriving_s": ready_s}


def retreat(job):
    cfg, scenario, candidate, seed = job
    radios = [cfg["radios"][name] for name in cfg["candidates"][candidate]]
    rng = random.Random(seed)
    team = Retreat(cfg["relays"], scenario["people"], Timer(cfg, radios), scenario["loss"], rng)
    rows = []
    for relay in range(cfg["relays"], 1, -1):
        team.run(rng.randrange(len(turns(team.nodes[BASE].map)) + 1))  # the button comes at any time of the round
        result = team.collect(relay, scenario["procedure"])
        rows.append({**scenario, "candidate": candidate, "seed": seed, "relays_before": relay, **(result or {})})
        if result is None:
            break
    return rows


def summarise(cfg, rows):
    print(f"{'procedure':12} {'people':>6} {'loss':>5} {'candidate':18} {'relays':>7} "
          f"{'signal: median':>14} {'p99':>6} {'max':>6} {'off: p99':>8} {'ready: median':>13} {'p99':>6} {'max':>6} "
          f"{'cases':>6} {'failed':>6}")
    for scenario in cfg["scenarios"]:
        for candidate in cfg["compared"]:
            for low, high in cfg["relay_groups"]:
                chosen = [r for r in rows if r["candidate"] == candidate and low <= r["relays_before"] <= high
                          and all(r[k] == scenario[k] for k in scenario)]
                done = [r for r in chosen if "signal_s" in r]
                values = [np.array([r[k] for r in done if r[k] is not None])
                          for k in ("signal_s", "off_s", "ready_after_arriving_s")]
                (m1, p1, x1), (_, p2, _), (m3, p3, x3) = (
                    (np.median(v), np.percentile(v, 99), v.max()) for v in values)
                failed = len(chosen) - len(done) + sum(r["ready_after_arriving_s"] is None for r in done)
                print(f"{scenario['procedure']:12} {scenario['people']:6} {scenario['loss']:5} {candidate:18} "
                      f"{low:3}-{high:<3} {m1:14.1f} {p1:6.1f} {x1:6.1f} {p2:8.1f} {m3:13.1f} {p3:6.1f} {x3:6.1f} "
                      f"{len(chosen):6} {failed:6}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("output", type=Path)
    parser.add_argument("--read", action="store_true")
    args = parser.parse_args()
    cfg = load(args.config)
    cfg["traffic"] = {**cfg["traffic"], "turnaround_s": cfg["pause_s"]}
    path = args.output / "collecting.json"
    if args.read:
        return summarise(cfg, json.loads(path.read_text())["results"])
    args.output.mkdir(parents=True, exist_ok=True)
    head = run_record(cfg["run_id"])
    print(json.dumps(head))
    jobs = [(cfg, s, c, seed) for s in cfg["scenarios"] for c in cfg["compared"] for seed in range(cfg["seeds"])]
    with Pool() as pool:
        rows = sum(pool.imap(retreat, jobs, chunksize=1), [])
    with open(path, "w") as file:
        json.dump({**head, "results": rows}, file)
    summarise(cfg, rows)


if __name__ == "__main__":
    main()
