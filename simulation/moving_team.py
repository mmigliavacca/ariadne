"""A team that walks while the map follows it: how often the map is behind, and how much later alarms arrive.

Usage: python3 simulation/moving_team.py simulation/moving_team.json OUTPUT_DIR [--tunnels N] [--read]
See docs/plans/moving-team.md.
"""

import argparse
import json
import os
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

from chain import turn_time_s  # noqa: E402
from collecting_radio import relay_margins, team_margins  # noqa: E402
from left_behind import Shadows  # noqa: E402
from mesh import packet_success, place_relays, rice_db  # noqa: E402
from record import run_record  # noqa: E402
from run import load, setup  # noqa: E402
from turns import NEWS_ROUNDS  # noqa: E402


def schedule(last, parents, people_first=False):
    """Turns of relays 0 to last in a line, with each person after the relay parents[k].

    Person k is node last + 1 + k. People speak after the relays beyond theirs, or before them.
    """
    def people_of(relay):
        return [node for k, p in enumerate(parents) if p == relay for node in (last + 1 + k, relay)]
    order = []
    for relay in range(last + 1):
        order.append(relay)
        if people_first:
            order += people_of(relay)
    for relay in range(last, -1, -1):
        if not people_first:
            order += people_of(relay)
        if relay:
            order.append(relay - 1)
    return np.array(order)


def farther_relays(heard_db, good_db):
    """The relay each person should come after, from the relays they hear. heard_db: {person: margins}.

    The farther of the two they hear best, if they hear both well. Somebody who hears none well only has
    the others: they go with whoever is farthest, so that the others speak after them and pass the message on.
    """
    targets = {}
    for person, links in heard_db.items():
        two = np.argsort(links)[-2:]
        if links[two[-1]] >= good_db:
            targets[person] = int(two.max() if links[two[0]] >= good_db else two[-1])
    farthest = max(targets.values(), default=None)
    for person, links in heard_db.items():
        targets.setdefault(person, int(links.argmax()) if farthest is None else farthest)
    return targets


class Walk:
    """A team that walks along the relays, one round at a time.

    near[k]: the relay that the entrance believes person k is at. parent[k]: the relay they come after in the map.
    """

    def __init__(self, cfg, scenario, rule, bands, relays_m, start, rng):
        self.cfg, self.rule, self.rng, self.bands = cfg, rule, rng, bands
        self.places = scenario.get("places", False)
        self.news_rounds = rule.get("news_rounds", cfg["chain"].get("news_rounds", NEWS_ROUNDS))
        self.direction = -1 if scenario.get("back") else 1
        self.relays_m, self.relays = relays_m, len(relays_m)
        self.last = start if self.places else self.relays - 1  # the last relay in the map
        self.placed, self.lost = self.last, None
        self.people = scenario.get("people", 10)
        self.gap_m = np.arange(self.people) * float(cfg["person_gap_m"])
        self.loss_db = scenario.get("later_loss_db", 0)
        self.good_db = cfg["reference"]["rule"]["margin_db"]
        self.speed = scenario.get("speed_m_per_s", cfg["walking_speed_m_per_s"])
        self.fixed = [relay_margins(cfg, b, relays_m, self.loss_db) for b in bands]
        self.shadows = Shadows(rng, cfg["shadow_m"])
        self.front_m, self.moved_m = float(relays_m[start]), 0.0
        self.near = np.full(self.people, start)
        self.follow_near()
        n = self.relays + self.people
        self.news = np.zeros(n, int)
        self.info = np.full((n, self.people), -1)  # latest round of each person known to each node
        self.round, self.time_s = 0, 0.0
        self.pending = None  # a change being announced: the round from which it applies, and what it does
        self.asked = {}  # relays placed, with the round from which the entrance can announce them
        self.wait_rounds = self.changes = 0
        self.reports, self.streak = {}, np.zeros(self.people, int)
        self.wanted = self.near.copy()
        radios = [b.radio for b in bands]
        self.out_s, self.back_s, self.free_s = (turn_time_s(cfg, radios, cfg["chain"][k])
                                                for k in ("out_bytes", "back_bytes", "map_bytes"))

    def follow_near(self):
        self.parent = np.minimum(self.near + self.rule.get("ahead", 0), self.last)

    def look_around(self):
        """Margins from where the team is now, in the order of the nodes: relays, then people."""
        # The first person leads: towards the far end the others are closer to the entrance
        team_m = np.maximum(self.front_m - self.direction * self.gap_m, 1.0)
        self.shadows.start(self.moved_m)
        self.moved_m, r, margins = 0.0, self.relays, []
        for band, fixed in zip(self.bands, self.fixed):
            moving = team_margins(self.cfg, band, self.relays_m, team_m, np.zeros(self.people, bool),
                                  self.direction < 0, self.loss_db, self.shadows)
            margin = np.full((r + self.people,) * 2, -200.0)
            margin[:r, :r] = fixed
            margin[r:] = moving
            margin[:, r:] = moving.T
            margins.append(margin)
        return margins

    # --- the map

    def change_map(self):
        """What the entrance does at the start of a round: apply a change, or announce the next one."""
        if self.pending and self.pending[0] == self.round:
            _, kind, people, relay = self.pending
            self.changes += 1
            self.pending = None
            if kind == "add":
                if self.rule.get("with_new_relay"):
                    self.near[self.near == self.last] = relay
                self.last = relay
            else:
                self.near[people] = relay
                self.streak[people] = 0
            self.follow_near()
        better = np.zeros(self.people, bool)
        known = [k for k in range(self.people) if self.info[0, k] in self.reports]
        heard = {k: self.reports[self.info[0, k]][k, :self.last + 1] for k in known}
        if self.rule.get("farther_of_two"):
            targets = farther_relays(heard, self.good_db)
        else:
            targets = {k: int(links.argmax()) for k, links in heard.items()}
        for k, target in targets.items():
            now = self.near[k]
            better[k] = target != now
            if not self.rule.get("farther_of_two"):  # that rule needs no levels, only the report in every message
                better[k] &= heard[k][target] >= heard[k][now] + self.rule["better_db"]
            self.streak[k] = self.streak[k] + 1 if better[k] else 0
            self.wanted[k] = target
        if self.pending:
            return
        due = [relay for relay, first in self.asked.items() if first <= self.round]
        ready = self.streak >= self.rule["for_rounds"]
        if due:
            del self.asked[due[0]]
            self.pending = (self.round + self.news_rounds - 1, "add", None, due[0])
        elif ready.any():
            relay = np.bincount(self.wanted[ready]).argmax()
            self.pending = (self.round + self.news_rounds - 1, "move", ready & (self.wanted == relay), relay)

    def place_relay(self):
        """The team stops for a round at the place of the next relay. Its request takes a round to reach the entrance."""
        if self.places and self.placed + 1 < self.relays and self.front_m >= self.relays_m[self.placed + 1]:
            self.placed += 1
            self.asked[self.placed] = self.round + 2
            self.front_m, self.wait_rounds = float(self.relays_m[self.placed]), 1

    # --- one round

    def run_round(self):
        """Times at which each person speaks, what the entrance learns and when, and if the map is behind."""
        self.round += 1
        self.change_map()
        margins = self.look_around()
        best = np.max(margins, axis=0)
        r = self.relays
        self.reports[self.round] = best[r:, :r]
        self.reports.pop(self.round - 10, None)
        order = schedule(self.last, self.parent, self.rule.get("people_first", False))
        order = np.where(order > self.last, order - self.last - 1 + r, order)
        first = np.zeros(len(order), bool)
        first[np.unique(order, return_index=True)[1]] = True
        out = first & (np.bincount(order, minlength=r + self.people)[order] > 1)
        ends_s = np.cumsum(np.where(out, self.out_s, self.back_s))
        starts_s = np.r_[0, ends_s[:-1]]
        fail = np.ones((len(order), r + self.people))
        for margin in margins:
            fade = rice_db(self.rng, margin.shape, self.cfg["rice_k_fixed_db"])
            level = (margin + np.triu(fade, 1) + np.triu(fade, 1).T)[order]
            quick = margin[order] + rice_db(self.rng, level.shape, self.cfg["rice_k_moving_db"])
            level[:, r:] = quick[:, r:]
            level[order >= r] = quick[order >= r]
            fail *= 1 - packet_success(level)
        heard = self.rng.random(fail.shape) > fail
        if self.lost is not None:
            heard[order == self.lost] = False
            heard[:, self.lost] = False
        self.news[0] = self.round
        sent_s, arrived_s = np.full((2, self.people), np.inf)
        arrivals = []  # person, round of the message, time
        for turn, sender in enumerate(order):
            if self.round - self.news[sender] >= self.news_rounds:
                continue
            if sender >= r:
                k = sender - r
                sent_s[k] = self.time_s + starts_s[turn]
                self.info[sender, k] = self.round
            to = heard[turn]
            if to[0] and sender:
                for k in np.flatnonzero(self.info[sender] > self.info[0]):
                    arrivals.append((int(k), int(self.info[sender, k]), self.time_s + ends_s[turn]))
            self.news[to] = np.maximum(self.news[to], self.news[sender])
            self.info[to] = np.maximum(self.info[to], self.info[sender])
        closest = best[r:, :self.last + 1].argmax(1)
        behind = closest > self.near
        round_s = ends_s[-1] + self.free_s
        self.time_s += round_s
        if self.wait_rounds:
            self.wait_rounds -= 1
        else:
            self.front_m += self.direction * self.speed * round_s
            self.moved_m += self.speed * round_s
        self.place_relay()
        return sent_s, arrivals, behind


def legs(relays_m, start, step):
    """The next two relays that are not in the same place as the one before. A team can leave two together."""
    stops, k = [], start
    while len(stops) < 2:
        k += step
        if abs(relays_m[k] - relays_m[stops[-1] if stops else start]) > 0:
            stops.append(k)
    return stops


def follow(cfg, scenario, rule, bands, relays_m, start, rng):
    """One walk of two legs. The first is only to reach a usual state of the map.

    In each round of the second leg every person presses the alarm once, at any time in that round.
    """
    walk = Walk(cfg, scenario, rule, bands, relays_m, start, rng)
    step = walk.direction
    middle_m, end_m = (float(relays_m[k]) for k in legs(relays_m, start, step))
    starts_s, sent, known, behind, measured, end_s = [], [], [], [], [], None
    # The last rounds only follow the alarms already raised
    while end_s is None or walk.time_s < end_s + cfg["alarm_limit_s"]:
        ahead_m = step * walk.front_m
        if scenario.get("lose") and walk.lost is None and ahead_m >= step * middle_m:
            # It stays in the map: the worst case, because the team goes on during the search for it
            walk.lost = int(rng.integers(1, max(start, 2))) if scenario["lose"] == "any" else walk.last
        starts_s.append(walk.time_s)
        sent_s, arrivals, late = walk.run_round()
        sent.append(sent_s)
        known += arrivals
        if end_s is None and ahead_m >= step * middle_m:
            measured.append(len(sent) - 1)
            behind.append(late)
        if end_s is None and measured and step * walk.front_m >= step * end_m:
            end_s = walk.time_s
    starts_s.append(walk.time_s)
    sent = np.array(sent)
    # When the entrance first knows each message of a person, or a later one
    known_s = np.full((len(sent), walk.people), np.inf)
    for k, number, at_s in known:
        known_s[:number, k] = np.minimum(known_s[:number, k], at_s)
    latency_s, late_map, in_round = [], [], 0
    for r, late in zip(measured, behind):
        length_s = starts_s[r + 1] - starts_s[r]
        for k, press_s in enumerate(rng.uniform(starts_s[r], starts_s[r + 1], walk.people)):
            # A person who has lost the network says nothing, and the alarm waits
            spoken = np.flatnonzero(np.isfinite(sent[:, k]) & (sent[:, k] >= press_s))
            latency_s.append(float(known_s[spoken[0], k] - press_s) if len(spoken) else np.inf)
            late_map.append(bool(late[k]))
            in_round += bool(np.isfinite(sent[r, k]) and known_s[r, k] - sent[r, k] < length_s)
    return {"latency_s": latency_s, "late_map": late_map, "in_round": in_round, "due": len(measured) * walk.people,
            "behind": float(np.mean(behind)), "all_behind": int(np.all(behind, axis=1).sum()),
            "rounds": len(measured), "changes": walk.changes,
            "round_s": float(np.diff(starts_s).max())}


def tunnel(job):
    cfg, name, seed = job
    scenario = cfg["moving_scenarios"][name]
    route, bands = setup(cfg, scenario, cfg["candidate"], seed)
    relays_m = np.asarray(place_relays(cfg, bands, route)[0][:cfg["max_relays"] + 1])
    rows = []
    step = -1 if scenario.get("back") else 1
    # Two legs must fit on both sides, so that walking in and out start from the same places
    usable = [k for k in range(len(relays_m)) if min(len(np.unique(relays_m[k:])), len(np.unique(relays_m[:k + 1]))) > 2]
    starts = np.array(usable)[np.linspace(0, len(usable) - 1, cfg["walks"]).round().astype(int)]
    for rule_name, rule in cfg["moving_rules"].items():
        for start in starts:
            # With new relays the network ends where the team is. One more than the walk needs is enough
            placed = relays_m[:legs(relays_m, start, 1)[1] + 2] if scenario.get("places") else relays_m
            rng = np.random.default_rng([seed, int(start), 17])  # the same draws for every rule
            rows.append({"scenario": name, "rule": rule_name, "seed": seed, "start": int(start), "step": step,
                         **follow(cfg, scenario, rule, bands, placed, start, rng)})
    return rows


def level(latency_s, percent):
    """Percentile of the latencies. Alarms that never arrive count as 999 s."""
    if not len(latency_s):
        return np.nan
    return np.percentile(np.where(np.isinf(latency_s), 999, latency_s), percent, method="higher")


def summarise(cfg, rows):
    print("\nshare of the time with the map behind: a person, the whole team | messages in their round, and in the worst tunnel | alarms | "
          "in 30 s | latency s: median, 99 %, max | 99 % with the map behind | 99 % at the far end of the route | "
          "changes of the map in a walk")
    for name in cfg["moving_scenarios"]:
        for rule in cfg["moving_rules"]:
            some = [r for r in rows if r["scenario"] == name and r["rule"] == rule]
            if not some:
                continue
            rounds = np.array([r["rounds"] for r in some])
            latency = np.concatenate([r["latency_s"] for r in some])
            late = np.concatenate([r["late_map"] for r in some]).astype(bool)
            far = np.concatenate([[r["start"] == max(q["start"] for q in some if q["seed"] == r["seed"])] * r["due"]
                                  for r in some])
            seeds = {r["seed"] for r in some}
            worst = min(sum(r["in_round"] for r in some if r["seed"] == s) / sum(r["due"] for r in some if r["seed"] == s)
                        for s in seeds)
            print(f"{name:42} {rule:44} {100 * np.average([r['behind'] for r in some], weights=rounds):5.1f} "
                  f"{100 * sum(r['all_behind'] for r in some) / rounds.sum():5.1f} % | "
                  f"{100 * sum(r['in_round'] for r in some) / sum(r['due'] for r in some):6.2f} {100 * worst:6.2f} % | "
                  f"{len(latency):6d} | {100 * np.mean(latency <= cfg['alarm_limit_s']):6.2f} % | "
                  + " ".join(f"{level(latency, q):6.2f}" for q in (50, 99, 100))
                  + f" | {level(latency[late], 99):6.2f} | {level(latency[far], 99):6.2f} | "
                  + f"{np.mean([r['changes'] for r in some]):.1f}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("output", type=Path)
    parser.add_argument("--tunnels", type=int, help="fewer tunnels, for a trial")
    parser.add_argument("--read", action="store_true")
    args = parser.parse_args()
    cfg = load(args.config)
    cfg["traffic"] = {**cfg["traffic"], "turnaround_s": cfg["pause_s"]}
    path = args.output / "moving_team.json"
    if args.read:
        return summarise(cfg, json.loads(path.read_text())["results"])
    args.output.mkdir(parents=True, exist_ok=True)
    head = run_record(cfg["run_id"])
    print(json.dumps(head))
    jobs = [(cfg, name, seed) for seed in range(args.tunnels or cfg["network_seeds"]) for name in cfg["moving_scenarios"]]
    with Pool() as pool:
        rows = sum(pool.imap(tunnel, jobs, chunksize=1), [])
    path.write_text(json.dumps({**head, "results": rows}))
    summarise(cfg, rows)


if __name__ == "__main__":
    main()
