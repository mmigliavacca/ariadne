"""A person who walks and places relays, guided only by what the devices have heard so far.

Usage: python3 simulation/placing.py simulation/placing.json OUTPUT_DIR [--tunnels N] [--read]
See docs/plans/placing-signal.md.
"""

import argparse
import itertools
import json
import os
from collections import deque
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

from chain import turn_time_s  # noqa: E402
from mesh import RELAY, WORN, packet_success, place_relays, rice_db  # noqa: E402
from record import run_record  # noqa: E402
from run import load, setup  # noqa: E402

GO, READY, PLACE = "go on", "get ready", "place now"


def round_length_s(relays, people, out_s, back_s):
    """A line of relays with everybody after the last one."""
    nodes = relays + people + 1
    out = relays + 1
    return out * out_s + (2 * nodes - out) * back_s


def signal(estimate_db, limit_db, ready_db):
    """What the device tells the person."""
    return PLACE if estimate_db < limit_db else READY if estimate_db < limit_db + ready_db else GO


class Tunnel:
    """The margins from every relay left so far, at the places after it."""

    def __init__(self, cfg, band, route, rng):
        self.cfg, self.band, self.route, self.rng = cfg, band, route, rng
        self.last = int(route.length_m // route.step_m)
        self.window = int(cfg["max_link_m"] // route.step_m)
        self.cells, self.on_stand, self.carried = [], [], []
        self.leave(0)

    def leave(self, cell):
        node, band, step = len(self.cells), self.band, self.route.step_m
        cells = np.arange(cell, min(cell + self.window, self.last) + 1)
        self.cells.append(cell)
        # The same draws as place_relays, so a relay left in the same place hears the same
        self.on_stand.append(band.mean_margin_db(cell * step, cells * step, RELAY)
                             + band.fading_db(node, self.window + 1)[:len(cells)])
        walking = np.random.default_rng([self.route.seed, 23, node]).standard_normal(self.window + 1)
        self.carried.append(band.mean_margin_db(cell * step, cells * step, WORN) + band.sigma_db * walking[:len(cells)])

    def margin_db(self, table, node, cell):
        k = cell - self.cells[node]
        return table[node][k] if 0 <= k < len(table[node]) else -200.0

    def heard_from(self):
        """The last two relays, or only the entrance at the start."""
        return range(max(len(self.cells) - 2, 0), len(self.cells))

    def spot(self, cell):
        """True margins of a relay left here towards the last two."""
        return [self.margin_db(self.on_stand, node, cell) for node in self.heard_from()]

    def looks_good(self, cell, limit_db):
        """What the relay measures at the spot in one round: two messages from each relay."""
        fade_db = rice_db(self.rng, (len(self.heard_from()), 2), self.cfg["rice_k_fixed_db"]).mean(1)
        return bool(np.all(np.array(self.spot(cell)) + fade_db >= limit_db))


def follow(cfg, band, route, case, out_s, back_s):
    """Walk to the end of the route or of the relays. Returns one row for each relay, and the rounds with nobody heard."""
    carried = cfg["carried"][case["carried"]]
    rng = np.random.default_rng([route.seed, 29])
    tunnel, step, good_db = Tunnel(cfg, band, route, rng), route.step_m, route.scenario["rule"]["margin_db"]
    rows, deaf, rounds, at_m, shadow = [], 0, 0, 0.0, rng.standard_normal(2)
    while len(rows) < cfg["max_relays_placed"]:
        history, ready_m, time_s = deque(), None, 0.0
        round_s = round_length_s(len(rows), cfg["people"], out_s, back_s)
        while True:
            moved_m = cfg["walking_speed_m_per_s"] * round_s
            at_m += moved_m
            cell = int(at_m // step)
            if cell >= tunnel.last:
                return rows, deaf, rounds
            keep = np.exp(-moved_m / cfg["shadow_m"])
            shadow = keep * shadow + np.sqrt(1 - keep**2) * rng.standard_normal(2)
            level = np.array([tunnel.margin_db(tunnel.carried, node, cell) for node in tunnel.heard_from()])
            if carried["behind_the_body"]:
                level = level - np.maximum(cfg["body_loss_db"] + cfg["body_sigma_db"] * shadow[:len(level)], 0)
            level = level[:, None] + rice_db(rng, (len(level), 2), cfg["rice_k_moving_db"])
            heard = rng.random(level.shape) < packet_success(level)
            time_s += round_s
            history.append((time_s, np.where(heard, level, cfg["lost_margin_db"]).mean(1)))
            while history[0][0] <= time_s - case["average_s"] and len(history) > 1:
                history.popleft()
            rounds += 1
            deaf += not heard.any()
            told = signal(np.mean([db for _, db in history], 0).min() + carried["correction_db"], case["limit_db"], cfg["ready_db"])
            if told != GO and ready_m is None:
                ready_m = at_m
            if told == PLACE:
                break
        # At the spot: green, or back a few steps and again
        # Next to the last relay is the last chance, as before a corner. Two together are enough
        together = len(tunnel.cells) > 1 and tunnel.cells[-2] == tunnel.cells[-1]
        asked_m, first = at_m, tunnel.cells[-1] + together
        spots = np.arange(max(cell, first), first - 1, -1)
        tries = next((k + 1 for k, c in enumerate(spots) if tunnel.looks_good(c, good_db)), None)
        if tries is None:
            alone = [c for c in spots if tunnel.margin_db(tunnel.on_stand, len(tunnel.cells) - 1, c) >= good_db]
            chosen, tries = (alone or [first])[0], len(spots)
        else:
            chosen = spots[tries - 1]
        margins = tunnel.spot(chosen)
        back_m = (max(cell, first) - chosen) * step
        rows.append({"at_m": float(chosen * step), "asked_m": float(asked_m), "ready_m": float(ready_m), "tries": int(tries),
                     "back_m": float(back_m), "time_s": float(back_m / cfg["walking_speed_m_per_s"] + tries * round_s),
                     "round_s": round_s, "margins_db": [float(m) for m in margins],
                     "one_link": bool(sum(m >= good_db - 3 for m in margins) < len(margins))})
        tunnel.leave(int(chosen))
        at_m = float(chosen * step)
    return rows, deaf, rounds


def job(task):
    cfg, seed = task
    route, bands = setup(cfg, {}, cfg["candidate"], seed)
    radios = [b.radio for b in bands]
    out_s, back_s = (turn_time_s(cfg, radios, cfg["chain"][k]) for k in ("out_bytes", "back_bytes"))
    known, weak = place_relays(cfg, bands, route)
    results = [{"case": None, "seed": seed, "relays": len(known) - 1, "one_link": int(weak),
                "reach_m": float(known[min(cfg["max_relays"], len(known) - 1)]) if len(known) > cfg["max_relays"] else route.length_m}]
    for carried, limit_db, average_s in itertools.product(cfg["carried"], cfg["limits_db"], cfg["average_s"]):
        case = {"carried": carried, "limit_db": limit_db, "average_s": average_s}
        rows, deaf, count = follow(cfg, bands[0], route, case, out_s, back_s)
        results.append({"case": case, "seed": seed, "relays": len(rows), "one_link": sum(r["one_link"] for r in rows),
                        "reach_m": rows[cfg["max_relays"] - 1]["at_m"] if len(rows) >= cfg["max_relays"] else route.length_m,
                        "deaf_rounds": deaf, "rounds": count, "placed": rows})
    return results


def summarise(cfg, results):
    def relays(some):
        needed = [r["relays"] for r in some]
        return (f"{np.median(needed):4.0f} {np.percentile(needed, 90, method='higher'):4.0f} "
                f"{np.mean([n <= cfg['max_relays'] for n in needed]) * 100:4.0f} % "
                f"{np.percentile([r['reach_m'] for r in some], 10, method='lower'):6.0f} m "
                f"{100 * sum(r['one_link'] for r in some) / sum(needed):5.1f} %")
    print("relays for the route: median, 90 %, tunnels within the limit, reach in 90 % of them | one link")
    print(f"{'perfect knowledge':28}", relays([r for r in results if r["case"] is None]))
    print("then: green at first try | walked back: mean, 90 %, max | time after the signal: median, 90 %, 99 % | "
          "within 10 s | for the whole route, median | from ready to place: 10 %, median | nobody heard")
    for carried, limit_db, average_s in itertools.product(cfg["carried"], cfg["limits_db"], cfg["average_s"]):
        case = {"carried": carried, "limit_db": limit_db, "average_s": average_s}
        some = [r for r in results if r["case"] == case]
        rows = [p for r in some for p in r["placed"]]
        back, time_s = np.array([p["back_m"] for p in rows]), np.array([p["time_s"] for p in rows])
        lead = [p["asked_m"] - p["ready_m"] for p in rows]
        print(f"{carried:6} {limit_db:3} dB {average_s:2} s average   ", relays(some),
              f"| {100 * np.mean([p['tries'] == 1 for p in rows]):4.0f} % | {back.mean():4.0f} {np.percentile(back, 90):4.0f} {back.max():4.0f} m | "
              + " ".join(f"{np.percentile(time_s, q):4.0f}" for q in (50, 90, 99)) + f" s | {100 * np.mean(time_s <= 10):3.0f} % | "
              f"{np.median([sum(p['time_s'] for p in r['placed']) for r in some]) / 60:3.0f} min | "
              f"{np.percentile(lead, 10):3.0f} {np.median(lead):3.0f} m | "
              f"{100 * sum(r['deaf_rounds'] for r in some) / sum(r['rounds'] for r in some):5.2f} %")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("output", type=Path)
    parser.add_argument("--tunnels", type=int, help="fewer tunnels, for a trial")
    parser.add_argument("--read", action="store_true")
    args = parser.parse_args()
    cfg = load(args.config)
    cfg["traffic"] = {**cfg["traffic"], "turnaround_s": cfg["pause_s"]}
    path = args.output / "placing.json"
    if args.read:
        return summarise(cfg, json.loads(path.read_text())["results"])
    args.output.mkdir(parents=True, exist_ok=True)
    head = run_record(cfg["run_id"])
    print(json.dumps(head))
    with Pool() as pool:
        results = sum(pool.imap(job, [(cfg, seed) for seed in range(args.tunnels or cfg["placement_seeds"])]), [])
    path.write_text(json.dumps({**head, "results": results}))
    summarise(cfg, results)


if __name__ == "__main__":
    main()
