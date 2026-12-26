"""Somebody stays behind while the team collects a relay: does the warning come in time, and does it help?

Usage: python3 simulation/left_behind.py simulation/left_behind.json OUTPUT_DIR [--read]
See docs/plans/left-behind.md.
"""

import argparse
import json
import os
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

from collecting import Timer  # noqa: E402
from collecting_radio import WalkingTeam  # noqa: E402
from mesh import place_relays  # noqa: E402
from record import run_record  # noqa: E402
from run import load, setup  # noqa: E402
from turns import BASE  # noqa: E402


class Shadows:
    """Normal draws that change little by little as people walk, instead of all at once in every round.

    Takes the place of the random generator in team_margins, which asks for the same arrays in the same order.
    """

    def __init__(self, rng, distance_m):
        self.rng, self.distance_m, self.kept, self.asked, self.keep = rng, distance_m, {}, 0, 0.0

    def start(self, moved_m):
        self.asked, self.keep = 0, np.exp(-moved_m / self.distance_m)

    def standard_normal(self, shape):
        key, self.asked = (self.asked, shape), self.asked + 1
        old = self.kept.get(key)
        new = self.rng.standard_normal(shape)
        self.kept[key] = new if old is None else self.keep * old + np.sqrt(1 - self.keep**2) * new
        return self.kept[key]


class Device:
    """The warning on one device. It starts when somebody is without a strong chain of links for long enough, and stops the same way."""

    def __init__(self, cfg):
        self.cfg, self.on, self.since = cfg, False, None

    def update(self, missing, time_s, round_now):
        if missing == self.on:
            self.since = None
            return
        self.since = self.since or (time_s, round_now)
        if time_s - self.since[0] >= self.cfg["warn_s"] and round_now - self.since[1] >= self.cfg["warn_rounds"] - 1:
            self.on, self.since = missing, None


class SlowTeam(WalkingTeam):
    """Everybody walks on their own. Those ahead stop while a device of theirs warns, and those behind close up."""

    def __init__(self, cfg, case, rule, bands, relays_m, timer, rng):
        self.shadows = Shadows(rng, cfg["shadow_m"])
        self.case, self.warn_db = case, rule["warn_db"]
        self.moved_m, self.stop_at_s, self.at_m = 0.0, np.inf, None
        super().__init__(cfg, {"people": case.get("people", 4), "straggler_m": case.get("last_behind_m", 0),
                               "close_db": self.warn_db or cfg["close_db"]}, bands, relays_m, timer, rng)
        self.at_m = self.front_m + self.gap_m
        self.speeds = np.full(len(self.people), float(cfg["walking_speed_m_per_s"]))
        self.speeds[-1] = case.get("last_speed_m_per_s", self.speeds[-1])
        self.left = self.speeds[-1] == 0
        self.devices = {p: Device(cfg) for p in self.people}
        self.held_s = self.back_m = 0.0
        self.lost_contact = self.confirmed = False

    def look_around(self):
        if self.at_m is not None:
            self.front_m, self.gap_m = self.at_m[0], self.at_m - self.at_m[0]
        self.shadows.start(self.moved_m)
        self.moved_m, rng, self.rng = 0.0, self.rng, self.shadows
        super().look_around()
        self.rng = rng

    def report(self):
        """A person only reports links with nodes heard in the last rounds."""
        super().report()
        for person in self.people:
            lately = self.heard_at[self.place[person]] > (self.round or 0) - self.cfg["heard_rounds"]
            node = self.nodes[person]
            node.hears_well = {k for k in node.hears_well if lately[k]}
            node.near = {p for p in node.near if lately[self.place[p]]}

    def moving(self):
        """Something has moved since the last look."""
        return self.moved_m > 0

    def walk(self, seconds):
        before_m, step_m = self.at_m.copy(), seconds * self.speeds
        stopped = self.time_s >= self.stop_at_s
        if not stopped:
            self.at_m[0] = max(self.at_m[0] - step_m[0], self.goal_m)
        else:
            self.held_s += seconds
            if self.lost_contact and self.at_m[0] < self.relays_m[-1]:  # back until somebody hears them again
                self.at_m[:-1] += step_m[0]
                self.back_m += step_m[0]
        gap_m = self.cfg["gathered_gap_m" if stopped or self.at_m[0] <= self.goal_m else "person_gap_m"]
        for k in range(1, len(self.at_m)):
            self.at_m[k] = max(self.at_m[k] - step_m[k], min(self.at_m[k - 1] + gap_m, self.at_m[k]))
        self.moved_m += np.abs(self.at_m - before_m).max()

    def warnings(self):
        """Once in each round. Returns whether the group and the last person are warned."""
        if self.warn_db is None:
            return False, False
        for person, device in self.devices.items():
            node = self.nodes[person]
            device.update(bool(node.left_behind()), self.time_s, node.round)
        others = self.people[:-1]
        group = any(self.devices[p].on for p in others)
        self.lost_contact = group and all(self.people[-1] in self.nodes[p].silent() for p in others)
        gathered = self.at_m[-1] - self.at_m[0] <= self.cfg["gathered_gap_m"] * len(others) + 1
        if group and gathered and self.time_s >= self.stop_at_s + self.cfg["reaction_s"]:
            self.confirmed = True  # they see each other, and press the button that silences the warning
        elif not group:
            self.confirmed = False
        stop = group and not self.confirmed and any(self.nodes[p].has_news() for p in others)
        if stop and np.isinf(self.stop_at_s):
            self.stop_at_s = self.time_s + self.cfg["reaction_s"]
        elif not stop and not (self.left and self.time_s >= self.stop_at_s):
            self.stop_at_s = np.inf  # nobody leaves somebody who doesn't move, once they know
        return group, self.devices[self.people[-1]].on

    def one_round(self):
        """Seconds of the round, and whether the last person had no path to the entrance during it."""
        before, start_s, now = self.without_path[-1], self.time_s, self.nodes[BASE].round
        while self.nodes[BASE].round == now:
            self.turn()
        self.report()
        return self.time_s - start_s, self.without_path[-1] > before

    def leg(self):
        """From the last relay, once it can be taken, to the one before it."""
        cfg, last = self.cfg, self.nodes[self.last]
        for _ in range(4):
            self.one_round()
        waited_s = 0.0
        while not last.can_be_collected() and waited_s < cfg["wait_s"]:
            waited_s += self.one_round()[0]
        start_s = self.time_s
        last.leaving = self.carried = True
        self.goal_m = self.relays_m[-2]
        self.look_around()
        lost, first, arrived_s, together_s = [], {"warned_s": None, "own_s": None}, None, None
        self.held_s = 0.0
        while self.time_s - start_s < cfg["longest_s"]:
            seconds, no_path = self.one_round()
            self.leave()
            now_s = self.time_s - start_s
            if no_path:
                lost.append((now_s - seconds, seconds))
            for key, on in zip(first, self.warnings()):
                first[key] = now_s if on and first[key] is None else first[key]
            if arrived_s is None and self.at_m[0] <= self.goal_m:
                arrived_s = now_s
            if together_s is None and self.at_m[-1] - self.goal_m <= cfg["person_gap_m"] * len(self.people):
                together_s = now_s
            waiting_s = self.held_s if arrived_s is None else now_s - arrived_s
            if arrived_s is not None and together_s is not None or self.left and waiting_s > cfg["after_arrival_s"]:
                break
        return {"relays": self.last, "distance_m": float(self.relays_m[-1] - self.relays_m[-2]), "waited_s": waited_s,
                "lost": lost, **first, "arrived_s": arrived_s, "held_s": self.held_s, "back_m": self.back_m,
                "end_s": self.time_s - start_s}


def tunnel(job):
    cfg, case, rule, seed = job
    route, bands = setup(cfg, {}, cfg["candidate"], seed)
    relays_m = place_relays(cfg, bands, route)[0][:cfg["max_relays"] + 1]
    timer = Timer(cfg, [b.radio for b in bands])
    rows = []
    for last in range(len(relays_m) - 1, 1, -cfg["every"]):
        rng = np.random.default_rng([seed, last, 13])  # the same draws for every rule
        team = SlowTeam(cfg, cfg["people_cases"][case], cfg["rules"][rule], bands, relays_m[:last + 1], timer, rng)
        rows.append({"case": case, "rule": rule, "seed": seed, **team.leg()})
    return rows


def longest_gap_s(lost):
    """Longest time in a row without a path."""
    longest = run_s = 0.0
    end_s = None
    for start_s, seconds in lost:
        run_s = run_s + seconds if end_s is not None and abs(start_s - end_s) < 1e-6 else seconds
        end_s, longest = start_s + seconds, max(longest, run_s)
    return longest


def summarise(cfg, rows):
    print("lost: legs in which the last person has no path for more than 10 s in all. time lost: share of the time, "
          "and seconds in the worst leg\nwarned first: of these legs, those in which the group was warned before the first loss"
          "\nnotice: seconds from the warning to the first loss. held: legs in which the group stops, and seconds for each leg")
    print(f"{'case':20} {'rule':11} {'legs':>4} {'lost':>6} {'time lost':>9} {'worst':>6} {'warned first':>12} "
          f"{'notice: median':>14} {'legs warned':>11} {'held s: mean':>12} {'p95':>5} {'longest gap: p95':>16} {'worst':>5}")
    for case in cfg["people_cases"]:
        for rule in cfg["rules"]:
            chosen = [r for r in rows if r["case"] == case and r["rule"] == rule]
            if not chosen:
                continue
            seconds = np.array([sum(s for _, s in r["lost"]) for r in chosen])
            lost = [r for r, s in zip(chosen, seconds) if s > 10]
            notice = np.array([r["lost"][0][0] - (np.inf if r["warned_s"] is None else r["warned_s"]) for r in lost])
            held, gaps = [r["held_s"] for r in chosen], [longest_gap_s(r["lost"]) for r in chosen]
            first = f"{100 * np.mean(notice >= 0):.0f}%" if lost else "-"
            median = f"{np.median(notice[notice >= 0]):.0f}" if (notice >= 0).any() else "-"
            print(f"{case:20} {rule:11} {len(chosen):4} {100 * len(lost) / len(chosen):5.1f}% "
                  f"{100 * seconds.sum() / sum(r['end_s'] for r in chosen):8.2f}% {seconds.max():6.0f} {first:>12} {median:>14} "
                  f"{100 * np.mean([r['warned_s'] is not None for r in chosen]):10.1f}% {np.mean(held):12.1f} "
                  f"{np.percentile(held, 95):5.0f} {np.percentile(gaps, 95):16.0f} {max(gaps):5.0f}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("output", type=Path)
    parser.add_argument("--read", action="store_true")
    args = parser.parse_args()
    cfg = load(args.config)
    cfg["traffic"] = {**cfg["traffic"], "turnaround_s": cfg["pause_s"]}
    path = args.output / "left_behind.json"
    if args.read:
        return summarise(cfg, json.loads(path.read_text())["results"])
    args.output.mkdir(parents=True, exist_ok=True)
    head = run_record(cfg["run_id"])
    print(json.dumps(head))
    jobs = [(cfg, c, r, seed) for seed in range(cfg["network_seeds"]) for c in cfg["people_cases"] for r in cfg["rules"]]
    with Pool() as pool:
        rows = sum(pool.imap(tunnel, jobs, chunksize=1), [])
    path.write_text(json.dumps({**head, "results": rows}))
    summarise(cfg, rows)


if __name__ == "__main__":
    main()
