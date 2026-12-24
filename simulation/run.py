"""Run the mesh simulation of every candidate and scenario.

Usage: python3 simulation/run.py simulation/mesh.json OUTPUT_DIR [--steps links,placement,network]
Writes one JSON file for each step, with the result of every seed, and prints a summary.
"""

import argparse
import json
import os
import platform
import subprocess
from datetime import datetime, timezone
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

from mesh import (Band, Route, airtime_s, coverage, place_relays, simulate_alarms,  # noqa: E402
                  single_losses_survived, slot_time_s)


def read(path):
    """A configuration file, on top of the one it extends."""
    with open(path) as file:
        cfg = json.load(file)
    return {**read(cfg["extends"]), **cfg} if "extends" in cfg else cfg


def load(path):
    cfg = read(path)
    with open(cfg["radios_file"]) as file:
        screening = json.load(file)
    cfg["traffic"] = screening["traffic"]
    cfg["battery_wh"], cfg["controller_power_w"] = screening["battery_wh"], screening["controller_power_w"]
    cfg["radios"] = {c["name"]: c for c in screening["candidates"]}
    return cfg


def setup(cfg, scenario, candidate, seed):
    route = Route(cfg, {**cfg["reference"], **scenario}, seed)
    return route, [Band(cfg, cfg["radios"][r], route) for r in cfg["candidates"][candidate]]


def links(cfg):
    """Longest link with the placing margin, in an average tunnel, without fading. No random part."""
    result = {}
    for walls, section in cfg["link_tunnels"]:
        for position in cfg["link_positions"]:
            scenario = {"walls": walls, "section_m": section, "relay_position": position, "corners_per_km": 0}
            for name in dict.fromkeys(r for c in cfg["candidates"].values() for r in c):
                route = Route(cfg, {**cfg["reference"], **scenario}, 0)
                route.wall_draws[:] = route.roughness_draw = 0
                band = Band(cfg, cfg["radios"][name], route)
                margin = band.table[0] - cfg["reference"]["rule"]["margin_db"]
                row = {"straight": reach(band.grid_m, margin)}
                for people in (1, 4):
                    row[f"{people} in the way"] = reach(band.grid_m, margin - people * cfg["body_loss_db"])
                for site in range(len(cfg["corner_loss_db"])):
                    route.corner_sites = np.array([site])
                    losses = []
                    for d in band.grid_m:
                        route.corners_m = np.array([d / 2])
                        losses.append(float(route.corner_loss_db(band.radio["frequency_hz"], 0.0, d)) if d else 0)
                    row[f"corner {site + 1}"] = reach(band.grid_m, margin - losses)
                result[f"{walls} {section[0]} x {section[1]} m, {position} | {name}"] = row
    return result


def reach(grid_m, margin_db):
    ok = np.flatnonzero(margin_db < 0)
    return float(grid_m[ok[0] - 1]) if len(ok) and ok[0] else float(grid_m[-1]) if not len(ok) else 0.0


def placement(job):
    cfg, name, candidate, seed = job
    route, bands = setup(cfg, cfg["placement_scenarios"][name], candidate, seed)
    relays_m, weak = place_relays(cfg, bands, route)
    kept = relays_m[:cfg["max_relays"] + 1]
    # Relay 0 is the base station
    return {"scenario": name, "candidate": candidate, "seed": seed, "relays": len(relays_m) - 1,
            "reach_m": route.length_m if len(relays_m) == len(kept) else float(kept[-1]), "weak_links": weak,
            "relays_2km": int(np.sum(relays_m[1:] < 2000)),
            "losses_survived": single_losses_survived(bands, route, kept, 0),
            "coverage": coverage(cfg, bands, route, kept, kept[-1]),
            "slopes_db_per_100m": [100 * b.slope_db_per_m for b in bands]}


def network(job):
    cfg, name, candidate, seed = job
    scenario = cfg["network_scenarios"][name]
    route, bands = setup(cfg, scenario, candidate, seed)
    relays_m, _ = place_relays(cfg, bands, route)
    kept = relays_m[:cfg["max_relays"] + 1]
    team = cfg["teams"][scenario.get("team", "4 people")]
    next_m = relays_m[len(kept)] if len(relays_m) > len(kept) else float(route.length_m)
    r = simulate_alarms(cfg, bands, route, kept, next_m, team, cfg["alarms_per_seed"], scenario.get("lost_relay", False))
    return {"scenario": name, "candidate": candidate, "seed": seed, "relays": len(kept) - 1,
            **{k: v.tolist() if isinstance(v, np.ndarray) else v for k, v in r.items()}}


def share(values, limit):
    return float(np.mean(np.asarray(values) <= limit))


def summarise(cfg, placed, alarms):
    if placed:
        print("\nrelays for the whole route: median, 90 %, worst | tunnels done with", cfg["max_relays"],
              "relays | reach with them: median, 10 %, worst | relays in the first 2 km, median | weak links "
              "| single losses survived, worst tunnel | places covered, mean and worst tunnel")
    for name in cfg["placement_scenarios"] if placed else []:
        print(name)
        for candidate in cfg["candidates"]:
            rows = [r for r in placed if r["scenario"] == name and r["candidate"] == candidate]
            relays, reach_m = [r["relays"] for r in rows], [r["reach_m"] for r in rows]
            print(f"  {candidate:22} {np.median(relays):4.0f} {np.percentile(relays, 90):4.0f} {max(relays):4d} | "
                  f"{100 * share(relays, cfg['max_relays']):4.0f} % | {np.median(reach_m):6.0f} "
                  f"{np.percentile(reach_m, 10):6.0f} {min(reach_m):6.0f} | "
                  f"{np.median([r['relays_2km'] for r in rows]):3.0f} | {sum(r['weak_links'] for r in rows):3d} | "
                  f"{100 * min(r['losses_survived'] for r in rows):4.0f} % | "
                  f"{100 * np.mean([r['coverage'] for r in rows]):6.2f} {100 * min(r['coverage'] for r in rows):6.2f} %")
    if alarms:
        print("\nalarms with a path / all | delivered out of all | with a path: delivered to base in 30 s, worst tunnel | latency s: median, 99 %, max "
              "| delivered to the whole team | status received")
    for name in cfg["network_scenarios"] if alarms else []:
        print(name)
        for candidate in cfg["candidates"]:
            rows = [r for r in alarms if r["scenario"] == name and r["candidate"] == candidate]
            latency = np.concatenate([r["latency_s"] for r in rows])
            limit = cfg["alarm_limit_s"]
            total, with_path = sum(r["alarms"] for r in rows), sum(r["with_path"] for r in rows)
            text = f"  {candidate:22} {with_path}/{total} | {100 * np.sum(latency <= limit) / total:6.2f} % | "
            if not with_path:
                print(text)
                continue
            finite = np.where(np.isinf(latency), 999, latency)
            print(text +
                  f"{100 * share(latency, limit):7.2f} % "
                  f"{100 * min(share(r['latency_s'], limit) for r in rows if r['latency_s']):6.1f} % | "
                  f"{np.median(finite):5.2f} {np.percentile(finite, 99):6.2f} {finite.max():6.2f} | "
                  f"{100 * share(np.concatenate([r['team_latency_s'] for r in rows]), limit):6.2f} % | "
                  f"{100 * np.mean(np.concatenate([r['status_received'] for r in rows])):6.2f} %")


def load_table(cfg):
    """Time to serve everyone, duty cycle and battery life with the whole chain of relays in use."""
    print("\nwith", cfg["max_relays"], "relays: slot ms, one flood s | for 4 and 10 people: cycle s (30 s allowed), "
          "relay duty cycle % (limit) | relay power mW, battery h")
    repeats = cfg["transmissions"]
    slots = cfg["max_relays"] + 1 + 2 + 2 * (repeats - 1)
    for name, parts in cfg["candidates"].items():
        radios = [cfg["radios"][r] for r in parts]
        slot = slot_time_s(cfg, radios)
        text, power = [], 0
        for people in cfg["traffic"]["team_sizes"]:
            messages = people + 1  # one status for each person and one message from the base station
            period = max(messages * slots * slot, cfg["traffic"]["status_interval_s"])
            duty = [messages * repeats * airtime_s(cfg, r) / period for r in radios]
            limits = "/".join("none" if r["duty_limit"] is None else f"{100 * r['duty_limit']:.0f}" for r in radios)
            text.append(f"{messages * slots * slot:5.1f} s, " + "/".join(f"{100 * d:.1f}" for d in duty) + f" ({limits})")
            power = cfg["controller_power_w"] + sum(r["rx_power_w"] + r["tx_power_w"] * d for r, d in zip(radios, duty))
        print(f"  {name:22} {1000 * slot:5.1f} {slots * slot:5.2f} | {' | '.join(text)} | "
              f"{1000 * power:4.0f} {cfg['battery_wh'] / power:4.0f}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("output", type=Path)
    parser.add_argument("--steps", default="links,placement,network")
    args = parser.parse_args()
    cfg = load(args.config)
    args.output.mkdir(parents=True, exist_ok=True)
    git = ["git", "-C", str(Path(__file__).parent)]
    record = {"run_id": cfg["run_id"], "started": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "commit": subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip(),
              "uncommitted_changes": bool(subprocess.check_output([*git, "status", "--porcelain"], text=True)),
              "python": platform.python_version(), "numpy": np.__version__, "steps": args.steps}
    print(json.dumps(record))
    steps = args.steps.split(",")
    results = {}
    with Pool() as pool:
        for step, work, seeds in (("placement", placement, cfg["placement_seeds"]),
                                  ("network", network, cfg["network_seeds"])):
            if step in steps:
                jobs = [(cfg, s, c, seed) for s in cfg[f"{step}_scenarios"] for c in cfg["candidates"]
                        for seed in range(seeds)]
                results[step] = pool.map(work, jobs, chunksize=2)
    if "links" in steps:
        results["links"] = links(cfg)
        print("\nlongest link with the placing margin, m:", ", ".join(next(iter(results["links"].values()))))
        for name, row in results["links"].items():
            print(f"  {name:62}", " ".join(f"{v:5.0f}" for v in row.values()))
        load_table(cfg)
    for step, rows in results.items():
        with open(args.output / f"{step}.json", "w") as file:
            json.dump({**record, "results": rows}, file)
    summarise(cfg, results.get("placement"), results.get("network"))


if __name__ == "__main__":
    main()
