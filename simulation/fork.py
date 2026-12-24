"""A tunnel with a side tunnel at 90 degrees: relays in both, and alarms over the scheduled chain.

A node has a branch (0 for the trunk and the main tunnel, 1 for the side tunnel) and its distance
from the entrance. Every pair of nodes lies on one of three straightened paths ("views"): main,
side (trunk and side tunnel), and cross (from the main tunnel beyond the junction to the side one).

Usage: python3 simulation/fork.py simulation/relay_chain_fork.json OUTPUT_DIR
"""

import argparse
import copy
import json
import os
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

from chain import follow_alarms  # noqa: E402
from mesh import RELAY, WORN, connected, place_relays  # noqa: E402
from record import run_record  # noqa: E402
from run import load, setup  # noqa: E402
from run_chain import groups, joined, percentiles, plain  # noqa: E402

MAIN, SIDE, CROSS = range(3)
FADING_KEY = 1000  # separates the fading draws of a relay towards the different views


class Fork:
    def __init__(self, cfg, scenario, candidate, seed):
        self.junction_m, self.branch_m = float(cfg["fork"]["junction_m"]), float(cfg["fork"]["branch_m"])
        self.cfg = cfg = {**cfg, "length_m": int(self.junction_m + self.branch_m)}
        self.route, self.bands = setup(cfg, scenario, candidate, seed)
        rng = np.random.default_rng([seed, 7])
        step = cfg["step_m"]
        count = round(self.route.scenario["corners_per_km"] * self.branch_m / 1000)
        cells = np.arange(4, int(self.branch_m // step) - 4)
        side_m = self.junction_m + np.sort(rng.choice(cells, count, replace=False)) * float(step)
        side_sites = rng.integers(len(cfg["corner_loss_db"]), size=count)
        turn_site = rng.integers(len(cfg["corner_loss_db"]))
        main_m, main_sites = self.route.corners_m, self.route.corner_sites
        trunk, beyond = main_m < self.junction_m, main_m > self.junction_m
        self.views = [self.bands]
        for before_m, before_sites in ((main_m[trunk], main_sites[trunk]),
                                       (2 * self.junction_m - main_m[beyond], main_sites[beyond])):
            route = copy.copy(self.route)
            route.corners_m = np.concatenate([before_m, [self.junction_m], side_m])
            route.corner_sites = np.concatenate([before_sites, [turn_site], side_sites])
            view = []
            for band in self.bands:
                band = copy.copy(band)
                band.route = route
                view.append(band)
            self.views.append(view)

    def view(self, branch, place_m, branches, places_m):
        """View of the pairs between one node and others, and both coordinates in it."""
        beyond, beyonds = place_m > self.junction_m, places_m > self.junction_m
        side, sides = branch == 1, branches == 1
        views = np.where(side | sides, SIDE, MAIN)
        views = np.where((side & ~sides & beyonds) | (sides & (not side) & beyond), CROSS, views)
        mirrored = 2 * self.junction_m - place_m
        own = np.where((views == CROSS) & (not side), mirrored, place_m)
        other = np.where((views == CROSS) & ~sides, 2 * self.junction_m - places_m, places_m)
        return views, own, other

    def margins_db(self, node, branch, place_m, branches, places_m, band, worn_ends=0, faded=True):
        """Mean margin from one node to others, with the fixed fading between relays."""
        views, own, other = self.view(branch, place_m, branches, places_m)
        result = np.empty(len(places_m))
        for v in np.unique(views):
            some = views == v
            b = self.views[v][band]
            margin = b.mean_margin_db(own[some][0], other[some], worn_ends)
            if faded:
                fades = np.append(b.fading_db(node + FADING_KEY * int(v), len(b.grid_m)), 0)
                cells = np.round(np.abs(other[some] - own[some][0]) / self.cfg["step_m"]).astype(int)
                margin = margin + fades[np.minimum(cells, len(b.grid_m))]
            result[some] = margin
        return result

    def best_db(self, node, branch, place_m, branches, places_m):
        return np.max([self.margins_db(node, branch, place_m, branches, places_m, k)
                       for k in range(len(self.bands))], axis=0)

    def place(self):
        """Relays of the trunk and main tunnel first, then the side tunnel. Sets branch, place_m, parents."""
        cfg = self.cfg
        rule, step = self.route.scenario["rule"], cfg["step_m"]
        main_m, _ = place_relays(cfg, self.bands, self.route)
        self.main_relays_beyond = int(np.sum(main_m > self.junction_m))
        branch, place_m = [0] * len(main_m), list(main_m)
        parents = [None, *range(len(main_m) - 1)]
        cells_m = self.junction_m + np.arange(0, self.branch_m + 1, step)
        sides = (cells_m > self.junction_m).astype(int)
        heard = [self.best_db(k, 0, p, sides, cells_m) for k, p in enumerate(place_m)]
        here, added_here = 0, 0

        def farthest(ok):
            places = here + 1 + np.flatnonzero(ok[here + 1:])
            if not len(places) or (places[0] - here) * step > cfg["give_up_m"]:
                return here
            gaps = np.flatnonzero(np.diff(places) * step > cfg["give_up_m"])
            return places[gaps[0]] if len(gaps) else places[-1]

        self.weak_links = 0
        while True:
            enough = np.sum(np.array(heard) >= rule["margin_db"], axis=0)
            target = farthest(enough >= rule["hears"])
            if target == here and added_here >= 2:
                self.weak_links += 1
                target = max(farthest(enough >= 1), here + 1)
            if target >= len(cells_m) - 1:
                break
            added_here = added_here + 1 if target == here else 1
            here = target
            links = [h[here] for h in heard]
            parents.append(int(np.argmax(links)))
            branch.append(int(sides[here]))
            place_m.append(cells_m[here])
            heard.append(self.best_db(len(place_m) - 1, branch[-1], place_m[-1], sides, cells_m))
        self.branch, self.place_m, self.parents = np.array(branch), np.array(place_m), parents
        self.added_by_side = len(place_m) - len(main_m)

    def relay_links_db(self):
        n = len(self.place_m)
        links = np.full((n, n), -200.0)
        for i in range(n - 1):
            links[i, i + 1:] = self.best_db(i, self.branch[i], self.place_m[i], self.branch[i + 1:], self.place_m[i + 1:])
        return np.maximum(links, links.T)

    def losses_survived(self):
        """Share of relays whose loss leaves all the others connected to the entrance."""
        links = self.relay_links_db()
        n = len(links)
        alive = ~np.eye(n, dtype=bool)[1:]
        reached = connected([np.broadcast_to(links, (n - 1, n, n))], alive, np.zeros(n - 1, int), 0)
        return float(np.mean((reached == alive).all(1)))

    def with_people(self, team, trials, rng):
        """Half of the team at the end of each tunnel. Returns kinds and margins, as mesh.team_in_tunnel."""
        cfg, relays = self.cfg, len(self.place_m)
        end_m = self.junction_m + self.branch_m
        branch, place_m = list(self.branch), list(self.place_m)
        for b in (0, 1):
            mine = self.place_m[(self.branch == b) | (self.place_m <= self.junction_m)]
            front = mine.max() + rng.random() * (end_m - mine.max())
            for k in range(team["people"] // 2):
                branch.append(b)
                place_m.append(max(front - k * team["person_gap_m"], self.junction_m + 1))
        branch, place_m = np.array(branch), np.array(place_m)
        n = len(place_m)
        kinds = np.array([RELAY] * relays + [WORN] * (n - relays))
        blockers = np.zeros((n, n), int)
        people = np.flatnonzero(kinds == WORN)
        for i in range(n):
            views, own, other = self.view(branch[i], place_m[i], branch, place_m)
            for v in np.unique(views):
                some = np.flatnonzero(views == v)
                # Everyone who stands on this path, in its coordinates
                on_path = [p for p in people if v == MAIN and branch[p] == 0 or v == SIDE and
                           (branch[p] == 1 or place_m[p] <= self.junction_m) or v == CROSS and
                           place_m[p] > self.junction_m]
                at = np.array([2 * self.junction_m - place_m[p] if v == CROSS and branch[p] == 0 else place_m[p]
                               for p in on_path])
                low, high = np.minimum(own[some], other[some]), np.maximum(own[some], other[some])
                if len(at):
                    blockers[i, some] = np.sum((at > low[:, None]) & (at < high[:, None]), axis=1)
        behind = np.zeros((n, n), int)
        for i in people:  # the wearer blocks every link towards the entrance or the other tunnel
            views, _, _ = self.view(branch[i], place_m[i], branch, place_m)
            behind[i] = np.where(views == CROSS, 1, place_m < place_m[i])
        blockers = blockers + behind + behind.T
        np.fill_diagonal(blockers, 0)
        body_draws = np.triu(rng.standard_normal((trials, n, n)), 1)
        body_draws += body_draws.transpose(0, 2, 1)
        body = np.maximum(blockers * cfg["body_loss_db"] + np.sqrt(blockers) * cfg["body_sigma_db"] * body_draws, 0)
        margins = []
        for k, band in enumerate(self.bands):
            mean = np.full((n, n), -200.0)
            for i in range(n - 1):
                later = np.arange(i + 1, n)
                for ends in np.unique(kinds[i] + kinds[later]):
                    some = later[kinds[i] + kinds[later] == ends]
                    mean[i, some] = self.margins_db(i, branch[i], place_m[i], branch[some], place_m[some], k,
                                                    int(ends), faded=ends == 0)
            mean = np.maximum(mean, mean.T)
            moving = np.triu(np.random.default_rng([self.route.seed, 3, band.group]).standard_normal((trials, n, n)), 1)
            moving += moving.transpose(0, 2, 1)
            margin = mean + moving * band.sigma_db * (np.add.outer(kinds, kinds) > 0) - body
            margin[:, np.arange(n), np.arange(n)] = -200
            margins.append(margin.astype(np.float32))
        return kinds, margins


def simulate(job):
    cfg, name, candidate, seed = job
    fork = Fork(cfg, cfg["fork_scenarios"][name], candidate, seed)
    fork.place()
    relays = len(fork.place_m)
    result = {"scenario": name, "candidate": candidate, "seed": seed, "relays": relays - 1,
              "added_by_side": fork.added_by_side, "main_relays_beyond": fork.main_relays_beyond,
              "relays_in_crossing": int(np.sum(fork.place_m[-fork.added_by_side:] == fork.junction_m)),
              "weak_links": fork.weak_links, "losses_survived": fork.losses_survived(), "runs": {}}
    if seed >= cfg["network_seeds"]:
        return result
    trials = cfg["alarms_per_seed"]
    closest = 1 + int(np.argmin(np.abs(fork.place_m[1:] - fork.junction_m)))
    for team_name, team in cfg["fork"]["teams"].items():
        for lost in ("any relay", "relay closest to the junction"):
            rng = np.random.default_rng([seed, 8])
            kinds, margins = fork.with_people(team, trials, rng)
            alive = np.ones((trials, len(kinds)), bool)
            gone = rng.integers(1, relays, size=trials)
            alive[np.arange(trials), gone if lost == "any relay" else closest] = False
            result["runs"][f"{team_name}, {lost}"] = plain(
                follow_alarms(cfg, fork.bands, margins, kinds, alive, team, rng, fork.parents))
    return result


def summarise(cfg, rows):
    print("\nrelays in all, median and 90 % | added by the side tunnel, main tunnel beyond the junction, "
          "difference: median, 90 % | in the crossing | weak links | single losses survived, mean and worst")
    for (name, candidate), some in groups(rows, "scenario", "candidate").items():
        def column(key):
            return np.array([r[key] for r in some])
        extra = column("added_by_side") - column("main_relays_beyond")
        print(f"{name:12} {candidate:18} {np.median(column('relays')):4.0f} {np.percentile(column('relays'), 90):4.0f} | "
              f"{np.median(column('added_by_side')):4.0f} {np.median(column('main_relays_beyond')):4.0f}  "
              f"{np.median(extra):+4.0f} {np.percentile(extra, 90):+4.0f} | {np.mean(column('relays_in_crossing')):4.1f} | "
              f"{column('weak_links').sum():3d} | {100 * column('losses_survived').mean():6.2f} % "
              f"{100 * column('losses_survived').min():6.2f} %")
    print("\nalarms with a path / all | in 30 s | latency s: median, 99 %, max | to the whole team s | longest round s")
    for (name, candidate), some in groups(rows, "scenario", "candidate").items():
        for run in some[0]["runs"]:
            runs = [r["runs"][run] for r in some if r["runs"]]
            latency = joined(runs, "latency_s")
            print(f"{name:12} {candidate:18} {run:42} {len(latency):5d} / {sum(r['alarms'] for r in runs)} | "
                  f"{100 * np.mean(latency <= cfg['alarm_limit_s']):6.2f} % | {percentiles(latency)} | "
                  f"{percentiles(joined(runs, 'team_latency_s'))} | {max(r['round_s'] for r in runs):5.2f}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cfg = load(args.config)
    args.output.mkdir(parents=True, exist_ok=True)
    record = run_record(cfg["run_id"])
    print(json.dumps(record))
    jobs = [(cfg, s, c, seed) for s in cfg["fork_scenarios"] for c in cfg["fork"]["candidates"]
            for seed in range(cfg["placement_seeds"])]
    with Pool() as pool:
        rows = list(pool.imap(simulate, jobs))
    with open(args.output / "fork.json", "w") as file:
        json.dump({**record, "results": rows}, file)
    summarise(cfg, rows)


if __name__ == "__main__":
    main()
