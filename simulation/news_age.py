"""How old the news of a node may be before it must be silent: who never speaks although they have a path.

Usage: python3 simulation/news_age.py simulation/news_age.json OUTPUT_DIR [--tunnels N] [--read]
See docs/plans/news-age.md.
"""

import argparse
import json
import os
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

from chain import Chain, attach_people, network_after_loss  # noqa: E402
from clock import Clocks  # noqa: E402
from listening import farther_of_two  # noqa: E402
from mesh import connected  # noqa: E402
from moving_team import level  # noqa: E402
from record import run_record  # noqa: E402
from run import load  # noqa: E402
from run_chain import tunnel  # noqa: E402


def follow(job):
    """Every person presses the alarm once, in the round in which the relays stop."""
    cfg, name, candidate, seed = job
    scenario = cfg["news_scenarios"][name]
    bands, route, relays_m, next_m, team, _ = tunnel(cfg, scenario, candidate, seed)
    trials, before, after = (cfg["news_age"][k] for k in ("trials", "rounds_before", "rounds_after"))
    relays, good_db = len(relays_m), cfg["reference"]["rule"]["margin_db"]
    clock = {**cfg["news_age"]["clock"], **scenario.get("clock", {})}
    rows = []
    for news_rounds in cfg["news_age"]["news_rounds"]:
        rng, _, kinds, margins, alive, _ = network_after_loss(
            cfg, bands, route, relays_m, next_m, team, trials, scenario["lost"], 15)
        if scenario["lost"] == 0:
            alive = np.ones_like(alive)
        best, n = np.max(margins, axis=0), len(kinds)
        maps = [farther_of_two(attach_people(best[t], relays, good_db), relays, best[t], good_db) for t in range(trials)]
        clocks = Clocks(clock, alive.shape, np.random.default_rng([route.seed, 16]))
        limits = {**cfg, "chain": {**cfg["chain"], "news_rounds": news_rounds}}
        chain = Chain(limits, bands, margins, kinds, np.ones_like(alive), rng, clocks=clocks, maps=maps)
        people = n - relays
        raised = np.full((trials, n, people), np.inf)
        for k in range(people):
            raised[:, relays + k, k] = rng.random(trials) * chain.round_s
        press_s = raised[:, relays:].diagonal(axis1=1, axis2=2)
        alarms, confirmed = np.zeros((2, trials, n, people), bool)
        alarm_s = np.full((trials, people), np.inf)
        silent = np.zeros((trials, n), int)
        present = np.zeros((trials, n), int)
        for r in range(before + after):
            if r == before:
                chain.alive = alive
            late = raised - (r - before) * chain.round_s[:, None, None] if r >= before else np.full_like(raised, np.inf)
            learnt, _, presence = chain.run_round(alarms, late, confirmed)
            confirmed[:, 0] = alarms[:, 0]
            new = np.isfinite(learnt[:, 0]) & (learnt[:, 0] >= 0) & np.isinf(alarm_s)
            alarm_s[new] = (learnt[:, 0] + (r - before) * chain.round_s[:, None])[new]
            if r >= before:
                present += presence
                silent += chain.round - chain.known_at_turn[0] >= news_rounds
        path = connected(margins, alive, np.zeros(trials, int), 0)
        rows.append({
            "scenario": name, "news_rounds": news_rounds, "seed": seed,
            "latency_s": (alarm_s - press_s)[path[:, relays:]].tolist(),
            "no_path": int((~path[:, relays:]).sum()),
            "present": present[:, relays:][path[:, relays:]].tolist(),
            "silent_people": silent[:, relays:][path[:, relays:]].tolist(),
            "silent_relays": silent[:, 1:relays][path[:, 1:relays]].tolist(),
            "clashes": clocks.clashes, "sent": clocks.sent})
    return rows


def summarise(cfg, rows):
    after = cfg["news_age"]["rounds_after"]
    print("\nnews good for, rounds | alarms with a path | not arrived in 30 s | never | latency s: 99 %, max | "
          "messages of people in their round | people silent for at least half of the rounds | "
          "relay turns silent | messages that overlap")
    for name in cfg["news_scenarios"]:
        for news_rounds in cfg["news_age"]["news_rounds"]:
            some = [r for r in rows if r["scenario"] == name and r["news_rounds"] == news_rounds]
            if not some:
                continue
            latency, present, people, relays = (np.concatenate([r[k] for r in some]) for k in (
                "latency_s", "present", "silent_people", "silent_relays"))
            print(f"{name:42} {news_rounds} | {len(latency):6d} | {int((latency > cfg['alarm_limit_s']).sum()):4d} | "
                  f"{int(np.isinf(latency).sum()):4d} | {level(latency, 99):6.2f} {level(latency, 100):6.2f} | "
                  f"{100 * present.mean() / after:6.2f} % | {int((people >= after / 2).sum()):4d} | "
                  f"{100 * relays.mean() / after:6.3f} % | {sum(r['clashes'] for r in some):4d} of {sum(r['sent'] for r in some)}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("output", type=Path)
    parser.add_argument("--tunnels", type=int, help="fewer tunnels, for a trial")
    parser.add_argument("--read", action="store_true")
    args = parser.parse_args()
    cfg = load(args.config)
    cfg["traffic"] = {**cfg["traffic"], "turnaround_s": cfg["pause_s"]}
    path = args.output / "news_age.json"
    if args.read:
        return summarise(cfg, json.loads(path.read_text())["results"])
    args.output.mkdir(parents=True, exist_ok=True)
    head = run_record(cfg["run_id"])
    print(json.dumps(head))
    jobs = [(cfg, name, candidate, seed) for name in cfg["news_scenarios"] for candidate in cfg["presence_candidates"]
            for seed in range(args.tunnels or cfg["network_seeds"])]
    with Pool() as pool:
        rows = sum(pool.imap(follow, jobs, chunksize=1), [])
    path.write_text(json.dumps({**head, "results": rows}))
    summarise(cfg, rows)


if __name__ == "__main__":
    main()
