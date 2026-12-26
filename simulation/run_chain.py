"""Compare the scheduled relay chain with flooding, and measure the reports of relays not online.

Usage: python3 simulation/run_chain.py simulation/relay_chain.json OUTPUT_DIR [--steps alarms,presence,clocks,airtime]
With --read, print the summary of the results already in OUTPUT_DIR.
"""

import argparse
import json
import os
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

from chain import (airtime_per_round_s, round_period_s, simulate_chain_alarms, simulate_presence,  # noqa: E402
                   turn_time_s)
from mesh import place_relays, simulate_alarms  # noqa: E402
from record import run_record  # noqa: E402
from run import load, setup  # noqa: E402
from turns import RelayMap, turns  # noqa: E402

MISSION_S = 8 * 3600


def tunnel(cfg, scenario, candidate, seed):
    route, bands = setup(cfg, scenario, candidate, seed)
    placed_m, _ = place_relays(cfg, bands, route)
    relays_m = placed_m[:cfg["max_relays"] + 1]
    next_m = placed_m[len(relays_m)] if len(placed_m) > len(relays_m) else float(route.length_m)
    team = cfg["teams"][scenario.get("team", "4 people")]
    return bands, route, relays_m, next_m, team, cfg["alarms_per_seed"]


def alarms(job):
    cfg, name, candidate, seed = job
    scenario = cfg["network_scenarios"][name]
    place = tunnel(cfg, scenario, candidate, seed)
    return [{"scenario": name, "candidate": candidate, "seed": seed, "protocol": protocol,
             "relays": len(place[2]) - 1, **plain(simulate(cfg, *place, scenario["lost"]))}
            for protocol, simulate in (("flooding", simulate_alarms), ("chain", simulate_chain_alarms))]


def presence(job):
    cfg, name, candidate, seed = job
    scenario = cfg["presence_scenarios"][name]
    place = tunnel(cfg, scenario, candidate, seed)
    return [{"scenario": name, "candidate": candidate, "seed": seed, "relays": len(place[2]) - 1,
             **plain(simulate_presence(cfg, *place, scenario["lost"], cfg["presence_rounds"]))}]


def clocks(job):
    cfg, name, candidate, seed = job
    scenario = cfg["clock_scenarios"][name]
    bands, route, relays_m, next_m, team, trials = tunnel(cfg, scenario, candidate, seed)
    rows = []
    for clock_name, clock in cfg["clocks"].items():
        timed = {**cfg, "traffic": {**cfg["traffic"], "turnaround_s": clock["pause_s"]}}
        result = simulate_chain_alarms(timed, bands, route, relays_m, next_m, team, trials, scenario["lost"],
                                       {**cfg["clock_common"], **clock})
        rows.append({"scenario": name, "candidate": candidate, "clock": clock_name, "seed": seed,
                     "relays": len(relays_m) - 1, **plain(result)})
    return rows


def with_rule(cfg, rule):
    return {**cfg, "chain": {**cfg["chain"], **cfg["period_rules"][rule]}}


def airtime(job):
    cfg, name, candidate, seed = job
    scenario = cfg["airtime_scenarios"][name]
    rows = []
    for relays in cfg["airtime_relays"]:
        bands, route, relays_m, next_m, team, trials = tunnel({**cfg, "max_relays": relays}, scenario, candidate, seed)
        if len(relays_m) - 1 < relays:
            continue  # the tunnel needs fewer
        for rule in cfg["period_rules"]:
            result = simulate_chain_alarms(with_rule(cfg, rule), bands, route, relays_m, next_m, team, trials,
                                           scenario["lost"] if relays else 0)
            rows.append({"scenario": name, "candidate": candidate, "relays": relays, "rule": rule, "seed": seed,
                         **plain(result)})
    return rows


def crowded_map(relays, people, branches, crowded):
    """Relays in a line, with everybody and any other branches of one relay after the same node."""
    relay_map = RelayMap()
    for relay in range(1, relays + 1):
        relay_map.add(relay, relay - 1)
    for branch in range(branches):
        relay_map.add(relays + 1 + branch, crowded)
    for person in range(people):
        relay_map.add(relays + branches + 1 + person, crowded)
    return np.array(turns(relay_map))


def summarise_airtime(cfg, rows):
    cfg = with_rule(cfg, "no wait")
    print("\ncalculated, everybody after the same node: share of the time in transmission, and round")
    for candidate in cfg["presence_candidates"]:
        radios = [cfg["radios"][name] for name in cfg["candidates"][candidate]]
        for radio in (r for r in radios if r["duty_limit"]):
            for relays, people, branches, crowded in cfg["crowded_networks"]:
                order = crowded_map(relays, people, branches, crowded)
                out_s, back_s = (turn_time_s(cfg, radios, cfg["chain"][k]) for k in ("out_bytes", "back_bytes"))
                outs = np.sum(np.bincount(order) > 1)
                turns_s = outs * out_s + (len(order) - outs + 1) * back_s  # with the free turn
                busy_s = airtime_per_round_s(cfg, radio, order).max()
                text = f"{candidate:16} {relays:2d} relays, {branches} side branches, {people:2d} people after node {crowded}: "
                for rule in cfg["period_rules"]:
                    period_s = round_period_s(with_rule(cfg, rule), radios, order, turns_s)
                    text += f"{rule} {100 * busy_s / period_s:5.1f} % {period_s:5.2f} s | "
                print(text)
    print("\nsimulated: alarms with a path | in 30 s | latency s: median, 99 %, max | receipt s | longest round s "
          "| largest share of the time in transmission")
    for (scenario, candidate, relays, rule), some in groups(rows, "scenario", "candidate", "relays", "rule").items():
        latency = joined(some, "latency_s")
        print(f"{scenario:36} {candidate:16} {relays:2d} relays {rule:12} {len(latency):5d} | "
              f"{100 * np.mean(latency <= cfg['alarm_limit_s']):6.2f} % | {percentiles(latency)} | "
              f"{percentiles(joined(some, 'receipt_s'))} | {max(r['round_s'] for r in some):5.2f} | "
              f"{100 * max(r['largest_duty'] for r in some):5.1f} %")


def plain(result):
    return {k: v.tolist() if isinstance(v, np.ndarray) else v for k, v in result.items()}


def groups(rows, *keys):
    return {key: [r for r in rows if tuple(r[k] for k in keys) == key]
            for key in dict.fromkeys(tuple(r[k] for k in keys) for r in rows)}


def percentiles(values):
    """An alarm that never arrives counts as 999 s."""
    values = np.where(np.isinf(values), 999, values)
    return " ".join(f"{np.percentile(values, q, method='higher'):6.2f}" for q in (50, 99, 100))


def joined(rows, key):
    return np.concatenate([r[key] for r in rows])


def summarise_alarms(cfg, rows):
    limit = cfg["alarm_limit_s"]
    print("\nalarms with a path | in 30 s, all and worst tunnel | latency s: median, 99 %, max "
          "| to the whole team s | receipt to the sender s | longest round s")
    for (scenario, candidate, protocol), some in groups(rows, "scenario", "candidate", "protocol").items():
        latency = joined(some, "latency_s")
        worst = min(np.mean(np.array(r["latency_s"]) <= limit) for r in some if len(r["latency_s"]))
        receipt = f"{percentiles(joined(some, 'receipt_s'))} | {max(r['round_s'] for r in some):5.2f}" \
            if protocol == "chain" else ""
        print(f"{scenario:46} {candidate:19} {protocol:8} {len(latency):5d} | "
              f"{100 * np.mean(latency <= limit):6.2f} % {100 * worst:6.2f} % | {percentiles(latency)} | "
              f"{percentiles(joined(some, 'team_latency_s'))} | {receipt}")


def summarise_presence(cfg, rows):
    print("\nreports about working relays per 8 h, share of tunnels with any "
          "| lost relay: reported in 30 s, time s: median, 99 %, max")
    for (scenario, candidate), some in groups(rows, "scenario", "candidate").items():
        missions = sum(r["observed_s"] for r in some) / MISSION_S
        received = np.sum([r["status_received"] for r in some], axis=0)
        print(f"{scenario}, {candidate}: {missions:.0f} missions, status received in one round "
              f"{100 * received[0] / received[1]:.2f} %")
        for name in some[0]["rules"]:
            count = [r["rules"][name][0] for r in some]
            # The loss happens up to one round before the first silent round
            found_s = np.concatenate([(np.array(r["rules"][name][1]) + 1) * r["round_s"] for r in some])
            found = f" | {100 * np.mean(found_s <= 30):6.2f} % {percentiles(found_s)}" if len(found_s) else ""
            print(f"  {name:15} {sum(count) / missions:8.3f} {100 * np.mean(np.array(count) > 0):4.0f} %{found}")


def summarise_clocks(cfg, rows):
    print("\nalarms with a path | in 30 s | latency s: median, 99 %, max | longest round s "
          "| overlaps / messages | smallest gap ms | largest offset between sender and receiver ms")
    for (scenario, candidate, clock), some in groups(rows, "scenario", "candidate", "clock").items():
        latency = joined(some, "latency_s")
        print(f"{scenario:46} {candidate:16} {clock:30} {len(latency):5d} | "
              f"{100 * np.mean(latency <= cfg['alarm_limit_s']):6.2f} % | {percentiles(latency)} | "
              f"{max(r['round_s'] for r in some):5.2f} | "
              f"{sum(r['clashes'] for r in some)} / {sum(r['sent'] for r in some)} | "
              f"{1000 * min(r['smallest_gap_s'] for r in some):6.3f} | "
              f"{1000 * max(r['largest_offset_s'] for r in some):6.3f}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("output", type=Path)
    parser.add_argument("--steps", default="alarms,presence")
    parser.add_argument("--read", action="store_true")
    args = parser.parse_args()
    cfg = load(args.config)
    if "pause_s" in cfg:
        cfg["traffic"] = {**cfg["traffic"], "turnaround_s": cfg["pause_s"]}
    args.output.mkdir(parents=True, exist_ok=True)
    head = {**run_record(cfg["run_id"]), "steps": args.steps}
    print(json.dumps(head))
    with Pool() as pool:
        for step, work, scenarios, candidates, summarise in (
                ("alarms", alarms, "network_scenarios", cfg["candidates"], summarise_alarms),
                ("presence", presence, "presence_scenarios", cfg["presence_candidates"], summarise_presence),
                ("clocks", clocks, "clock_scenarios", cfg["presence_candidates"], summarise_clocks),
                ("airtime", airtime, "airtime_scenarios", cfg["presence_candidates"], summarise_airtime)):
            path = args.output / f"{step}.json"
            if args.read:
                if path.exists():
                    summarise(cfg, json.loads(path.read_text())["results"])
            elif step in args.steps.split(","):
                jobs = [(cfg, s, c, seed) for s in cfg[scenarios] for c in candidates
                        for seed in range(cfg["network_seeds"])]
                rows = sum(pool.imap(work, jobs, chunksize=1), [])
                with open(path, "w") as file:
                    json.dump({**head, "results": rows}, file)
                summarise(cfg, rows)


if __name__ == "__main__":
    main()
