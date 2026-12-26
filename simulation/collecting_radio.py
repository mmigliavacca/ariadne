"""Collecting the relays, with the radio signal of the tunnel and a team that walks out.

Usage: python3 simulation/collecting_radio.py simulation/collecting_radio.json OUTPUT_DIR
With --hearing, only how well a team next to the last relay hears the one before it. With --read, print the summary of the results already in OUTPUT_DIR. See docs/plans/collecting-radio.md.
"""

import argparse
import json
import os
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

from collecting import Timer, line  # noqa: E402
from mesh import packet_success, place_relays, rice_db  # noqa: E402
from node import Entrance, Node  # noqa: E402
from record import run_record  # noqa: E402
from run import load, setup  # noqa: E402
from turns import BASE, PEOPLE  # noqa: E402

FAINT_DB = -8  # below this margin a message is neither received nor in the way of others


def relay_margins(cfg, band, relays_m, later_loss_db):
    """Margin of every pair of relays, without people in the way: the team is at the far end."""
    n = len(relays_m)
    margin = np.full((n, n), -200.0)
    for i in range(n - 1):
        fades = np.append(band.fading_db(i, len(band.grid_m)), 0)
        cells = np.round((relays_m[i + 1:] - relays_m[i]) / band.route.step_m).astype(int)
        margin[i, i + 1:] = (band.mean_margin_db(relays_m[i], relays_m[i + 1:])
                             + fades[np.minimum(cells, len(band.grid_m))] - later_loss_db)
    return np.maximum(margin, margin.T)


def team_margins(cfg, band, relays_m, team_m, on_back, faces_entrance, later_loss_db, rng):
    """Margin from everything carried by the team to every node: relays first, then the team in the same order.

    on_back: carried on the back instead of on the chest, so the wearer blocks the other direction.
    """
    nodes_m = np.concatenate([relays_m, team_m])
    relays, people_m = len(relays_m), team_m[~on_back]
    low, high = np.minimum.outer(team_m, nodes_m), np.maximum.outer(team_m, nodes_m)
    blockers = sum(((p > low) & (p < high)).astype(int) for p in people_m)
    free_side = np.where(on_back != faces_entrance, -1, 1)  # -1: towards the entrance
    side = np.sign(nodes_m[None, :] - team_m[:, None])
    blocked = side == -free_side[:, None]
    blockers = blockers + blocked
    blockers[:, relays:] += blocked[:, relays:].T
    body = np.maximum(blockers * cfg["body_loss_db"]
                      + np.sqrt(blockers) * cfg["body_sigma_db"] * rng.standard_normal(blockers.shape), 0)
    slow = band.sigma_db * rng.standard_normal(blockers.shape)
    margin = np.stack([np.concatenate([band.mean_margin_db(m, relays_m, 1), band.mean_margin_db(m, team_m, 2)])
                       for m in team_m]) + slow - body - later_loss_db
    inside = margin[:, relays:]
    inside[:] = np.triu(inside, 1) + np.triu(inside, 1).T
    np.fill_diagonal(inside, -200)
    return margin


class WalkingTeam:
    """A network in steady state whose last relay is reached by the team. Time goes on one turn at a time."""

    def __init__(self, cfg, scenario, bands, relays_m, timer, rng):
        self.cfg, self.scenario, self.bands, self.timer, self.rng = cfg, scenario, bands, timer, rng
        self.relays_m, self.last = relays_m, len(relays_m) - 1
        count = scenario.get("people", 4)
        self.people = list(PEOPLE[:count])
        relay_map = line(self.last, count)
        self.nodes = {n: Entrance(relay_map) if n == BASE else Node(n, relay_map) for n in relay_map.parent}
        self.offline = set()
        if scenario.get("lost") and self.last > 2:
            self.offline = {int(rng.integers(1, self.last - 1))}
            for node in self.nodes.values():
                node.offline = self.offline
        self.gap_m = np.arange(count) * float(cfg["person_gap_m"])
        self.close_db = scenario.get("close_db", cfg["close_db"])
        self.gap_m[-1] += scenario.get("straggler_m", 0)
        self.front_m, self.goal_m = relays_m[-1], relays_m[-1]
        self.carried = False
        self.time_s, self.round = 0.0, None
        self.fixed = [relay_margins(cfg, b, relays_m, scenario.get("later_loss_db", 0)) for b in bands]
        self.numbers = [*range(self.last + 1), *self.people]
        self.place = {n: k for k, n in enumerate(self.numbers)}
        self.off = set(self.offline)
        self.without_path, self.rounds = np.zeros(count), 0
        self.heard_at = np.full((len(self.numbers), len(self.numbers)), -100)  # last round in which one heard the other
        self.look_around()

    # --- signal

    def look_around(self):
        """Margins from where the team is now."""
        r, count = self.last + 1, len(self.people)
        team_m = self.front_m + self.gap_m
        on_back = np.zeros(count, bool)
        if self.carried:
            team_m, on_back = np.append(team_m, self.front_m), np.append(on_back, True)
        self.margins = []
        for band, fixed in zip(self.bands, self.fixed):
            moving = team_margins(self.cfg, band, self.relays_m, team_m, on_back,
                                  self.scenario.get("faces_entrance", True), self.scenario.get("later_loss_db", 0),
                                  self.rng)
            margin = np.full((r + count, r + count), -200.0)
            margin[:r, :r] = fixed
            margin[r:, :] = moving[:count, :r + count]
            margin[:, r:] = margin[r:, :].T
            if self.carried:  # the relay taken is with the first person now
                own = moving[count].copy()
                own[self.last] = -200
                margin[self.last, :], margin[:, self.last] = own[:r + count], own[:r + count]
                margin[self.last, r:] = margin[r:, self.last] = moving[count, r:r + count]
            self.margins.append(margin)
        self.best = np.max(self.margins, axis=0)
        self.best[:, [self.place[n] for n in self.off]] = -200
        self.best[[self.place[n] for n in self.off], :] = -200
        self.report()

    def report(self):
        """What each person says in every message about their links."""
        r = self.last + 1
        for person in self.people:
            heard = self.best[self.place[person]]
            node = self.nodes[person]
            node.hears_well = {int(k) for k in np.argsort(heard[:r])[-2:] if heard[k] >= self.cfg["well_db"]}
            node.near = {p for p in self.people if heard[self.place[p]] >= self.close_db}

    def count_paths(self):
        """People with no chain of links to the entrance in this round."""
        links = self.best > 0
        reached = np.zeros(len(links), bool)
        reached[0] = True
        while (new := reached | links[reached].any(0)).sum() > reached.sum():
            reached = new
        self.without_path += ~reached[self.last + 1:]
        self.rounds += 1

    # --- time

    def turn(self):
        base = self.nodes[BASE]
        if base.round != self.round:
            self.round = base.round
            if self.moving():
                self.look_around()
            self.count_paths()
            self.faded = [m + np.triu(f, 1) + np.triu(f, 1).T for m, f in
                          ((m, rice_db(self.rng, m.shape, self.cfg["rice_k_fixed_db"])) for m in self.margins)]
        seconds = self.timer.turn_s(base)
        self.time_s += seconds
        self.walk(seconds)
        on = [node for n, node in self.nodes.items() if n not in self.off]
        sent = {node.number: m for node in on if (m := node.message())}
        if len(sent) == 1:
            [(sender, message)] = sent.items()
            for k in np.flatnonzero(self.received(sender)):
                if self.numbers[k] not in self.off and self.numbers[k] != sender:
                    self.nodes[self.numbers[k]].hear(message, self.close(sender, self.numbers[k]))
                    self.heard_at[k, self.place[sender]] = self.round
        elif sent:
            senders = [self.place[s] for s in sent]
            got = {s: self.received(s) for s in sent}
            for node in on:
                audible = [s for s, k in zip(sent, senders) if self.best[k, self.place[node.number]] > FAINT_DB]
                if node.number not in sent and len(audible) == 1 and got[audible[0]][self.place[node.number]]:
                    node.hear(sent[audible[0]], self.close(audible[0], node.number))
                    self.heard_at[self.place[node.number], self.place[audible[0]]] = self.round
        for node in on:
            node.advance()

    def walk(self, seconds):
        self.front_m = max(self.front_m - seconds * self.cfg["walking_speed_m_per_s"], self.goal_m)

    def close(self, sender, receiver):
        return self.best[self.place[sender], self.place[receiver]] >= self.close_db

    def moving(self):
        return self.front_m > self.goal_m

    def received(self, sender):
        k, r = self.place[sender], self.last + 1
        fail = np.ones(len(self.numbers))
        for margin, faded in zip(self.margins, self.faded):
            level = faded[k].copy()
            quick = np.arange(len(level)) >= r  # somebody who moves at one end
            if self.carried:
                quick[self.last] = True
            if k >= r or self.carried and sender == self.last:
                quick[:] = True
            level[quick] = margin[k, quick] + rice_db(self.rng, (int(quick.sum()),), self.cfg["rice_k_moving_db"])
            fail *= 1 - packet_success(level)
        return self.rng.random(len(fail)) > fail

    def until(self, condition, limit_s):
        """Seconds until the condition holds, or None."""
        start_s = self.time_s
        while not condition():
            if self.time_s - start_s > limit_s:
                return None
            self.turn()
        return self.time_s - start_s

    def collect(self):
        """Take the last relay, walk to the one before it, and see when that one can be taken."""
        last, before = self.nodes[self.last], self.nodes[self.last - 1]
        limit_s = self.cfg["blocked_after_s"]
        for _ in range(4 * (len(last.schedule) + 1) + int(self.rng.integers(len(last.schedule) + 1))):
            self.turn()
        first_wait_s = self.until(lambda: last.can_be_collected(), limit_s)
        self.without_path[:], self.rounds = 0, 0
        start_s = self.time_s
        last.leaving = self.carried = True
        self.goal_m = self.relays_m[-2]
        self.look_around()
        distance_m = float(self.front_m - self.goal_m)
        told_s = arrived_s = None
        while arrived_s is None or told_s is None:
            self.turn()
            if told_s is None and before.is_last():
                told_s = self.time_s - start_s
            if arrived_s is None and not self.moving():
                arrived_s = self.time_s - start_s
                self.look_around()
                break
        wait_s = self.until(lambda: self.leave() or before.can_be_collected(), limit_s)
        if told_s is None and before.is_last():
            told_s = self.time_s - start_s
        return {"relays": self.last, "distance_m": distance_m, "first_wait_s": first_wait_s, "told_s": told_s,
                "arrived_s": arrived_s, "wait_s": wait_s,
                "rounds": self.rounds, "without_path": self.without_path.tolist()}

    def leave(self):
        """The relay taken turns itself off when it is out of its own map."""
        if self.last not in self.off and self.last not in self.nodes[self.last].map.parent:
            self.off.add(self.last)
            self.best[self.last, :] = self.best[:, self.last] = -200
            self.report()
        return False


def lost_messages(cfg, bands, relays_m, scenario, rng, draws=400):
    """Share of messages lost between a relay and the next one, the one after, and both copies together."""
    fixed = [relay_margins(cfg, b, relays_m, scenario.get("later_loss_db", 0)) for b in bands]
    result = {}
    for steps in (1, 2):
        i = np.arange(len(relays_m) - steps)
        fail = np.ones((draws, len(i)))
        for margin in fixed:
            fail *= 1 - packet_success(margin[i, i + steps] + rice_db(rng, fail.shape, cfg["rice_k_fixed_db"]))
        result[steps] = fail.mean(0)
    both = result[1][1:] * result[2] if len(relays_m) > 2 else np.array([])
    return {"one step": result[1].tolist(), "two steps": result[2].tolist(), "both copies": both.tolist()}


def tunnel(job):
    cfg, name, candidate, seed = job
    scenario = cfg["cases"][name]
    route, bands = setup(cfg, {}, candidate, seed)
    placed_m, _ = place_relays(cfg, bands, route)
    relays_m = placed_m[:cfg["max_relays"] + 1]
    timer_radios = [b.radio for b in bands]
    rng = np.random.default_rng([seed, 11])
    rows = []
    for last in range(len(relays_m) - 1, 1, -cfg["every"]):
        team = WalkingTeam(cfg, scenario, bands, relays_m[:last + 1], Timer(cfg, timer_radios), rng)
        rows.append({"case": name, "candidate": candidate, "seed": seed, **team.collect()})
    return rows, {"case": name, "candidate": candidate, "seed": seed,
                  **lost_messages(cfg, bands, relays_m, scenario, rng)}


def hearing(job):
    """Margin of the relay before the last one, for each person of a team next to the last one."""
    cfg, name, candidate, seed = job
    route, bands = setup(cfg, {}, candidate, seed)
    relays_m = place_relays(cfg, bands, route)[0][:cfg["max_relays"] + 1]
    rng = np.random.default_rng([seed, 12])
    timer = Timer(cfg, [b.radio for b in bands])
    teams = [WalkingTeam(cfg, cfg["cases"][name], bands, relays_m[:last + 1], timer, rng)
             for last in range(len(relays_m) - 1, 1, -cfg["hearing_every"])]
    return candidate, [t.best[t.last + 1:, t.last - 1].tolist() for t in teams]


def summarise_hearing(cfg, done):
    for candidate in cfg["compared"]:
        margin_db = np.array(sum((rows for c, rows in done if c == candidate), []))
        well = margin_db >= cfg["well_db"]
        print(f"{candidate:18} {len(margin_db)} teams. Median, dB:", np.median(margin_db, 0).round(),
              "lowest tenth:", np.percentile(margin_db, 10, axis=0).round(),
              "heard well, %:", (100 * well.mean(0)).round(), f"by all: {100 * well.all(1).mean():.0f}")


def summarise(cfg, rows, losses):
    print("messages lost between relays, % of messages: mean / 95th percentile of the links / worst link; "
          "links over 10 % and over 30 %")
    for name in cfg["loss_cases"]:
        for candidate in cfg["compared"]:
            chosen = [x for x in losses if x["case"] == name and x["candidate"] == candidate]
            for kind in ("one step", "two steps", "both copies"):
                v = 100 * np.concatenate([x[kind] for x in chosen])
                print(f"{name:34} {candidate:18} {kind:12} {v.mean():6.2f} / {np.percentile(v, 95):5.1f} / {v.max():5.1f}"
                      f"   {100 * np.mean(v > 10):5.1f} %  {100 * np.mean(v > 30):5.1f} %")
    print("\ndark: the last relay does not say that it can be taken, with the team next to it for "
          f"{cfg['blocked_after_s']} s\ntold: from taking a relay until the one before knows it is the last. wait: on arrival, until it can be taken"
          "\nno path: share of the time without a path to the entrance while walking, for the last person apart")
    print(f"{'case':34} {'candidate':18} {'cases':>5} {'dark':>6} {'told: median':>12} {'p99':>6} {'wait: none':>10} {'median':>6} "
          f"{'p90':>6} {'p99':>6} {'max':>6} {'blocked':>8} {'no path':>8} {'last one':>8}")
    for name in cfg["cases"]:
        for candidate in cfg["compared"]:
            chosen = [r for r in rows if r["case"] == name and r["candidate"] == candidate]
            if not chosen:
                continue
            told = np.array([np.inf if r["told_s"] is None else r["told_s"] for r in chosen])
            wait = np.array([np.inf if r["wait_s"] is None else r["wait_s"] for r in chosen])
            paths = sum(np.array(r["without_path"]) for r in chosen) / sum(r["rounds"] for r in chosen)
            q = lambda v, p: np.percentile(v, p, method="higher")  # noqa: E731
            print(f"{name:34} {candidate:18} {len(chosen):5} "
                  f"{100 * np.mean([r['first_wait_s'] is None for r in chosen]):5.1f}% {q(told, 50):12.1f} {q(told, 99):6.1f} "
                  f"{100 * np.mean(wait == 0):9.1f}% {q(wait, 50):6.1f} {q(wait, 90):6.1f} {q(wait, 99):6.1f} "
                  f"{wait.max():6.1f} {100 * np.mean(np.isinf(wait)):7.1f}% "
                  f"{100 * paths[:-1].mean():7.2f}% {100 * paths[-1]:7.2f}%")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("output", type=Path)
    parser.add_argument("--read", action="store_true")
    parser.add_argument("--hearing", action="store_true")
    args = parser.parse_args()
    cfg = load(args.config)
    cfg["traffic"] = {**cfg["traffic"], "turnaround_s": cfg["pause_s"]}
    path = args.output / "collecting_radio.json"
    if args.read:
        saved = json.loads(path.read_text())
        return summarise(cfg, saved["results"], saved["losses"])
    args.output.mkdir(parents=True, exist_ok=True)
    head = run_record(cfg["run_id"])
    print(json.dumps(head))
    if args.hearing:
        jobs = [(cfg, "4 people", c, seed) for c in cfg["compared"] for seed in range(cfg["network_seeds"])]
        with Pool() as pool:
            done = pool.map(hearing, jobs)
        with open(args.output / "hearing.json", "w") as file:
            json.dump({**head, "results": done}, file)
        return summarise_hearing(cfg, done)
    jobs = [(cfg, name, c, seed) for seed in range(cfg["network_seeds"]) for name in cfg["cases"]
            for c in cfg["compared"]]
    with Pool() as pool:
        done = list(pool.imap(tunnel, jobs, chunksize=1))
    rows, losses = sum((r for r, _ in done), []), [x for _, x in done]
    with open(path, "w") as file:
        json.dump({**head, "results": rows, "losses": losses}, file)
    summarise(cfg, rows, losses)


if __name__ == "__main__":
    main()
