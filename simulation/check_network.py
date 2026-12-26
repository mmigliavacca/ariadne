"""Run the same networks in chain.py and in network simulators, and compare.

See docs/plans/ns3-check.md and docs/plans/omnetpp-check.md.
Usage: python3 simulation/check_network.py CONFIG OUTPUT_DIR [--ns3 NS3_DIR] [--omnetpp BUILD_DIR]
The programs must be built first, see docs/resources/network-simulators.md.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from itertools import combinations
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402

from chain import attach_people, draw_alarms, follow_alarms, network_after_loss, simulate_presence  # noqa: E402
from clock import Clocks  # noqa: E402
from mesh import RELAY  # noqa: E402
from record import run_record  # noqa: E402
from run import load  # noqa: E402
from run_chain import MISSION_S, groups, joined, percentiles, plain, tunnel  # noqa: E402


def write_case(file, relay_map, relays, alarm_nodes, rounds_before, rounds, wait_s, alive, place_m, margin_db):
    """One network, as ns3/relay-chain.cc and omnetpp/relay_chain.cc expect it."""
    n = len(alive)
    added = range(1, n)  # the programs take the branches in this order: by number, as turns.turns does
    parent = [0] + [relay_map.parent[node] for node in range(1, n)]
    for values, kind in (([n, relays, len(alarm_nodes), rounds_before, rounds], "<i4"), ([wait_s], "<f8"),
                         (list(added), "<i4"), (parent, "<i4"), (alarm_nodes, "<i4"), (alive, "u1"),
                         (place_m, "<f8"), (margin_db, "<f4")):
        file.write(np.ascontiguousarray(values, dtype=kind).tobytes())


def run_program(command, **kwargs):
    done = subprocess.run([str(part) for part in command], capture_output=True, text=True, check=False, **kwargs)
    if done.returncode:
        raise RuntimeError(f"{command[0]} stopped: {(done.stderr + done.stdout)[-2000:]}")
    return done.stdout


def run_ns3(folder, case_file, cfg, clock, exact, seed, cases, nodes):
    """Results of every case of the file, in order."""
    program = next((folder / "build" / "scratch").glob("ns3*-relay-chain*"))
    options = {"input": case_file, "run": seed + 1, "exact": int(exact), "outBytes": cfg["chain"]["out_bytes"],
               "backBytes": cfg["chain"]["back_bytes"], "pauseS": clock["pause_s"], "errorPpm": clock["error_ppm"],
               "timestampErrorS": clock["timestamp_error_s"], "listenEarlyS": clock["listen_early_s"],
               "fixedKDb": cfg["rice_k_fixed_db"], "movingKDb": cfg["rice_k_moving_db"]}
    return run_program([program, *(f"--{k}={v}" for k, v in options.items())]).splitlines()


def run_omnetpp(folder, case_file, cfg, clock, exact, seed, cases, nodes):
    """Results of every case of the file, in order. OMNeT++ makes one run of each case."""
    result_file = case_file.with_suffix(".jsonl")
    source = Path(__file__).resolve().parent / "omnetpp" / "omnetpp.ini"
    options = {
        "seed-set": f"${{{seed * cases}..{(seed + 1) * cases - 1} ! case}}",
        "*.numNodes": nodes,
        "*.observer.case": f"${{case=0..{cases - 1}}}", "*.observer.caseFile": f'"{case_file}"',
        "*.observer.resultFile": f'"{result_file}"', "*.observer.outBytes": cfg["chain"]["out_bytes"],
        "*.observer.backBytes": cfg["chain"]["back_bytes"], "*.observer.bandwidth": "812kHz",
        "*.observer.pause": f"{clock['pause_s']}s", "**.chain.errorPpm": clock["error_ppm"],
        "**.chain.timestampError": f"{clock['timestamp_error_s']}s", "**.chain.listenEarly": f"{clock['listen_early_s']}s",
        "**.analogModel.fixedK": f"{cfg['rice_k_fixed_db']}dB", "**.analogModel.movingK": f"{cfg['rice_k_moving_db']}dB",
        "**.analogModel.exact": str(exact).lower()}
    ini_file = case_file.with_suffix(".ini")
    ini_file.write_text("\n".join([f"include {source}", *(f"{k} = {v}" for k, v in options.items())]) + "\n")
    run_program([folder / "run", "-u", "Cmdenv", "-f", ini_file], cwd=case_file.parent)
    return result_file.read_text().splitlines()


COUNTS = ("sent", "missed_turns", "interfered", "resynchronised")
SIMULATORS = {"ns-3": run_ns3, "OMNeT++": run_omnetpp}


def compare(job):
    cfg, folders, name, seed = job
    scenario = cfg["check_scenarios"][name]
    clock = {**cfg["check_clock"], **scenario.get("clock", {})}
    exact = scenario["step"] == "exact"
    cfg = {**cfg, "traffic": {**cfg["traffic"], "turnaround_s": clock["pause_s"]}}
    if exact:
        clock = {**clock, "error_ppm": 0, "timestamp_error_s": 0, "hop_delay_s": 0}
        cfg.update(rice_k_fixed_db=60, rice_k_moving_db=60)
    bands, route, relays_m, next_m, team, _ = tunnel(cfg, scenario, cfg["check_candidate"], seed)
    trials, relays = scenario["trials"], len(relays_m)
    row = {"scenario": name, "seed": seed, "relays": relays - 1}

    def network(stream):
        rng, nodes_m, kinds, margins, alive, first = network_after_loss(
            cfg, bands, route, relays_m, next_m, team, trials, scenario["lost"], stream)
        if exact:
            margins = [np.where(m > 0, 40, -200).astype(np.float32) for m in margins]
        return rng, nodes_m, kinds, margins, alive, first

    def simulated(path, nodes):
        for side, folder in folders.items():
            lines = SIMULATORS[side](folder, path, cfg, clock, exact, seed, trials, nodes)
            results = [json.loads(line) for line in lines]
            if len(results) != trials:
                raise RuntimeError(f"{side}: {len(results)} results of {trials}")
            row[side] = {k: sum(r[k] for r in results) for k in COUNTS}
            row[side]["round_s"] = max(r["round_s"] for r in results)
            yield row[side], results

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "cases.bin"
        if scenario["step"] == "reports":
            _, nodes_m, kinds, margins, alive, first = network(6)
            with open(path, "wb") as file:
                for t in range(trials):
                    relay_map = attach_people(margins[0][t], relays, cfg["reference"]["rule"]["margin_db"])
                    write_case(file, relay_map, relays, [], 0, scenario["rounds"], 0, alive[t], nodes_m, margins[0][t])
            ours = simulate_presence(cfg, bands, route, relays_m, next_m, team, trials, scenario["lost"],
                                     scenario["rounds"])
            row["chain.py"] = {"false": ours["rules"]["silent 3"][0], "found_round": ours["rules"]["silent 3"][1]}
            row["observed_s"] = ours["observed_s"]
            for side, results in simulated(path, len(nodes_m)):
                reports = [r["reports"] for r in results]
                side["false"] = int(sum(relay != first[t] for t in range(trials) for _, relay in reports[t]))
                side["found_round"] = [min((r for r, relay in reports[t] if relay == first[t]), default=float("inf"))
                                       for t in range(trials)]
        else:
            rng, nodes_m, kinds, margins, alive, _ = network(4)
            chain, people, has_path, wait_s = draw_alarms(cfg, bands, margins, kinds, alive, team, rng)
            rounds = int(cfg["alarm_limit_s"] / chain.round_s[0]) + 2
            with open(path, "wb") as file:
                for t in range(trials):
                    write_case(file, chain.maps[t], int(np.sum(kinds == RELAY)), people[t], clock["rounds_before"],
                               rounds, wait_s[t], alive[t], nodes_m, margins[0][t])
            some = np.take_along_axis(has_path, people, 1)
            for side, results in simulated(path, len(nodes_m)):
                latency_s = np.array([r["latency_s"] for r in results], float)[some]
                receipt_s = np.array([r["receipt_s"][0] for r in results], float)[some[:, 0]]
                side["latency_s"] = np.where(np.isnan(latency_s), np.inf, latency_s).tolist()
                side["receipt_s"] = np.where(np.isnan(receipt_s), np.inf, receipt_s).tolist()
            # The same draws again, for the same alarms
            rng, _, kinds, margins, alive, _ = network(4)
            clocks = Clocks(clock, alive.shape, np.random.default_rng([route.seed, 9]))
            row["chain.py"] = plain(follow_alarms(cfg, bands, margins, kinds, alive, team, rng, None, clocks,
                                                  clock["rounds_before"]))
    return row


def summarise(cfg, rows):
    pause_s = cfg["check_clock"]["pause_s"]
    simulators = [side for side in SIMULATORS if side in rows[0]]
    for (name,), some in groups(rows, "scenario").items():
        step = cfg["check_scenarios"][name]["step"]
        print(f"\n{name}: {len(some)} tunnels")
        if step == "reports":
            missions = sum(r["observed_s"] for r in some) / MISSION_S
            for side in ("chain.py", *simulators):
                false = sum(r[side]["false"] for r in some)
                print(f"  {side:8} false reports {false} in {missions:.1f} missions, "
                      f"lost relay reported after {percentiles(joined([r[side] for r in some], 'found_round'))} rounds")
        else:
            for what in ("latency_s", "receipt_s"):
                values = {side: np.asarray(joined([r[side] for r in some], what)) for side in ("chain.py", *simulators)}
                # chain.py counts the pause after the message, the simulators stop at its end
                values["chain.py"] = values["chain.py"] - pause_s
                for side, times_s in values.items():
                    print(f"  {what:9} {side:8} {len(times_s):5d} | in {cfg['alarm_limit_s']} s "
                          f"{100 * np.mean(times_s <= cfg['alarm_limit_s']):6.2f} % | "
                          f"median, 99 %, max {percentiles(times_s)}")
                for a, b in combinations(values, 2):
                    same = np.isclose(values[a], values[b], rtol=0, atol=1e-3)
                    print(f"  {what:9} in the same turn in {a} and {b}: {same.sum()} of {len(same)}")
        for side in simulators:
            total = {k: sum(r[side][k] for r in some) for k in COUNTS}
            print(f"  {side}: {total}, longest round {max(r[side]['round_s'] for r in some):.3f} s")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("output", type=Path)
    parser.add_argument("--ns3", type=Path, help="folder of ns-3, with relay-chain.cc built in it")
    parser.add_argument("--omnetpp", type=Path, help="folder made by omnetpp/build.sh")
    parser.add_argument("--tunnels", type=int, help="fewer tunnels, for a trial")
    args = parser.parse_args()
    cfg = load(args.config)
    folders = {side: folder.resolve() for side, folder in (("ns-3", args.ns3), ("OMNeT++", args.omnetpp)) if folder}
    if not folders:
        parser.error("give --ns3, --omnetpp or both")
    args.output.mkdir(parents=True, exist_ok=True)
    head = {**run_record(cfg["run_id"]), "simulators": {s: (f / "VERSION").read_text().strip() for s, f in folders.items()}}
    print(json.dumps(head))
    jobs = [(cfg, folders, name, seed) for name in cfg["check_scenarios"]
            for seed in range(args.tunnels or cfg["network_seeds"])]
    with Pool() as pool:
        rows = list(pool.imap(compare, jobs, chunksize=1))
    with open(args.output / "network_check.json", "w") as file:
        json.dump({**head, "results": rows}, file)
    summarise(cfg, rows)


if __name__ == "__main__":
    main()
