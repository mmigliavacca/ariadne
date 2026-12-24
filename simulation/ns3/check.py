"""Run the same networks in chain.py and in ns-3, and compare. See docs/plans/ns3-check.md.

Usage: python3 simulation/ns3/check.py simulation/relay_chain_ns3.json OUTPUT_DIR --ns3 NS3_DIR
relay-chain.cc must be built in NS3_DIR first, see docs/resources/network-simulators.md.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).parents[1]))

import numpy as np  # noqa: E402

from chain import attach_people, draw_alarms, follow_alarms, network_after_loss, simulate_presence  # noqa: E402
from clock import Clocks  # noqa: E402
from mesh import RELAY  # noqa: E402
from record import run_record  # noqa: E402
from run import load  # noqa: E402
from run_chain import MISSION_S, groups, joined, percentiles, plain, tunnel  # noqa: E402


def write_case(file, relay_map, relays, alarm_nodes, rounds_before, rounds, wait_s, alive, place_m, margin_db):
    """One network, as Case::Read in relay-chain.cc expects it."""
    n = len(alive)
    added = list(relay_map.parent)[1:]
    parent = [0] + [relay_map.parent[node] for node in range(1, n)]
    for values, kind in (([n, relays, len(alarm_nodes), rounds_before, rounds], "<i4"), ([wait_s], "<f8"),
                         (added, "<i4"), (parent, "<i4"), (alarm_nodes, "<i4"), (alive, "u1"),
                         (place_m, "<f8"), (margin_db, "<f4")):
        file.write(np.ascontiguousarray(values, dtype=kind).tobytes())


def run_ns3(program, case_file, cfg, clock, exact, run):
    options = {"input": case_file, "run": run, "exact": int(exact), "outBytes": cfg["chain"]["out_bytes"],
               "backBytes": cfg["chain"]["back_bytes"], "pauseS": clock["pause_s"], "errorPpm": clock["error_ppm"],
               "timestampErrorS": clock["timestamp_error_s"], "listenEarlyS": clock["listen_early_s"],
               "fixedKDb": cfg["rice_k_fixed_db"], "movingKDb": cfg["rice_k_moving_db"]}
    done = subprocess.run([program, *(f"--{k}={v}" for k, v in options.items())],
                          capture_output=True, text=True, check=False)
    if done.returncode:
        raise RuntimeError(f"ns-3 stopped: {done.stderr[-2000:]}")
    return [json.loads(line) for line in done.stdout.splitlines()]


def compare(job):
    cfg, program, name, seed = job
    scenario = cfg["ns3_scenarios"][name]
    clock = cfg["ns3_clock"]
    exact = scenario["step"] == "exact"
    cfg = {**cfg, "traffic": {**cfg["traffic"], "turnaround_s": clock["pause_s"]}}
    if exact:
        clock = {**clock, "error_ppm": 0, "timestamp_error_s": 0, "hop_delay_s": 0}
        cfg.update(rice_k_fixed_db=60, rice_k_moving_db=60)
    bands, route, relays_m, next_m, team, _ = tunnel(cfg, scenario, cfg["ns3_candidate"], seed)
    trials, relays = scenario["trials"], len(relays_m)
    row = {"scenario": name, "seed": seed, "relays": relays - 1}

    def network(stream):
        rng, nodes_m, kinds, margins, alive, first = network_after_loss(
            cfg, bands, route, relays_m, next_m, team, trials, scenario["lost"], stream)
        if exact:
            margins = [np.where(m > 0, 40, -200).astype(np.float32) for m in margins]
        return rng, nodes_m, kinds, margins, alive, first

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "cases.bin"
        if scenario["step"] == "reports":
            _, nodes_m, kinds, margins, alive, first = network(6)
            with open(path, "wb") as file:
                for t in range(trials):
                    relay_map = attach_people(margins[0][t], relays, cfg["reference"]["rule"]["margin_db"])
                    write_case(file, relay_map, relays, [], 0, scenario["rounds"], 0, alive[t], nodes_m, margins[0][t])
            theirs = run_ns3(program, path, cfg, clock, exact, seed + 1)
            ours = simulate_presence(cfg, bands, route, relays_m, next_m, team, trials, scenario["lost"],
                                     scenario["rounds"])
            reports = [r["reports"] for r in theirs]
            row["chain.py"] = {"false": ours["rules"]["silent 3"][0], "found_round": ours["rules"]["silent 3"][1]}
            row["ns-3"] = {
                "false": int(sum(relay != first[t] for t in range(trials) for _, relay in reports[t])),
                "found_round": [min((r for r, relay in reports[t] if relay == first[t]), default=float("inf"))
                                for t in range(trials)]}
            row["observed_s"] = ours["observed_s"]
        else:
            rng, nodes_m, kinds, margins, alive, _ = network(4)
            chain, people, has_path, wait_s = draw_alarms(cfg, bands, margins, kinds, alive, team, rng)
            rounds = int(cfg["alarm_limit_s"] / chain.round_s) + 2
            with open(path, "wb") as file:
                for t in range(trials):
                    write_case(file, chain.maps[t], int(np.sum(kinds == RELAY)), people[t], clock["rounds_before"],
                               rounds, wait_s[t], alive[t], nodes_m, margins[0][t])
            theirs = run_ns3(program, path, cfg, clock, exact, seed + 1)
            # The same draws again, for the same alarms
            rng, _, kinds, margins, alive, _ = network(4)
            clocks = Clocks(clock, alive.shape, np.random.default_rng([route.seed, 9]))
            row["chain.py"] = plain(follow_alarms(cfg, bands, margins, kinds, alive, team, rng, None, clocks,
                                                  clock["rounds_before"]))
            some = np.take_along_axis(has_path, people, 1)
            row["ns-3"] = {"latency_s": np.array([r["latency_s"] for r in theirs], float)[some],
                           "receipt_s": np.array([r["receipt_s"][0] for r in theirs], float)[some[:, 0]]}
            row["ns-3"] = {k: np.where(np.isnan(v), np.inf, v).tolist() for k, v in row["ns-3"].items()}
    row["ns-3"].update({k: sum(r[k] for r in theirs) for k in ("sent", "missed_turns", "interfered", "resynchronised")},
                       round_s=max(r["round_s"] for r in theirs))
    return row


def summarise(cfg, rows):
    pause_s = cfg["ns3_clock"]["pause_s"]
    for (name,), some in groups(rows, "scenario").items():
        step = cfg["ns3_scenarios"][name]["step"]
        print(f"\n{name}: {len(some)} tunnels")
        if step == "reports":
            missions = sum(r["observed_s"] for r in some) / MISSION_S
            for side in ("chain.py", "ns-3"):
                false = sum(r[side]["false"] for r in some)
                print(f"  {side:8} false reports {false} in {missions:.1f} missions, "
                      f"lost relay reported after {percentiles(joined([r[side] for r in some], 'found_round'))} rounds")
        else:
            for what in ("latency_s", "receipt_s"):
                ours, theirs = (joined([r[side] for r in some], what) for side in ("chain.py", "ns-3"))
                # chain.py counts the pause after the message, ns-3 stops at its end
                gap = np.abs(ours - pause_s - theirs)
                same = (gap < 1e-3) | (np.isinf(ours) & np.isinf(theirs))
                for side, values in (("chain.py", ours), ("ns-3", theirs)):
                    print(f"  {what:9} {side:8} {len(values):5d} | in {cfg['alarm_limit_s']} s "
                          f"{100 * np.mean(values <= cfg['alarm_limit_s']):6.2f} % | median, 99 %, max {percentiles(values)}")
                print(f"  {what:9} in the same turn: {same.sum()} of {len(same)}")
        total = {k: sum(r["ns-3"][k] for r in some) for k in ("sent", "missed_turns", "interfered", "resynchronised")}
        print(f"  ns-3: {total}, longest round {max(r['ns-3']['round_s'] for r in some):.3f} s")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("output", type=Path)
    parser.add_argument("--ns3", type=Path, required=True)
    parser.add_argument("--tunnels", type=int, help="fewer tunnels, for a trial")
    args = parser.parse_args()
    cfg = load(args.config)
    program = next((args.ns3 / "build" / "scratch").glob("ns3*-relay-chain*"))
    args.output.mkdir(parents=True, exist_ok=True)
    head = {**run_record(cfg["run_id"]), "ns3": (args.ns3 / "VERSION").read_text().strip()}
    print(json.dumps(head))
    jobs = [(cfg, str(program), name, seed) for name in cfg["ns3_scenarios"]
            for seed in range(args.tunnels or cfg["network_seeds"])]
    with Pool() as pool:
        rows = list(pool.imap(compare, jobs, chunksize=1))
    with open(args.output / "ns3_check.json", "w") as file:
        json.dump({**head, "results": rows}, file)
    summarise(cfg, rows)


if __name__ == "__main__":
    main()
