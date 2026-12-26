"""Intervals between the statuses of a person at the entrance, for different ways of choosing who sends one.

A status travels in the same messages as the presence of the person, so it arrives in the same cases.
See docs/plans/statuses.md.
"""

import argparse
import json
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from chain import Chain, network_after_loss, turn_time_s
from mesh import connected
from record import run_record
from run import load
from run_chain import groups, tunnel

NEVER = -1000


def in_turn(rounds, people, places):
    """Everybody in turn, a few people for each round, going on from where the round before stopped."""
    due = np.zeros((rounds, people), bool)
    for place in range(min(places, people)):
        due[np.arange(rounds), (np.arange(rounds) * min(places, people) + place) % people] = True
    return due


def follow_statuses(heard, known, turns, names):
    """Who sends a status that arrives: [round, person].

    turns: people who send in each round because it is their turn. names: more people, whom the entrance chooses
    in round r for round r + 1: those whose last status is the oldest. People not heard in the round before come
    last, so that somebody without a path does not take the place of the others.
    known[r]: latest round of the entrance known to each person in their turn of round r.
    """
    rounds, people = heard.shape
    received = np.zeros((rounds, people), bool)
    due = in_turn(rounds + 1, people, turns) if turns else np.zeros((rounds + 1, people), bool)
    last = np.full(people, NEVER)  # round of the last status
    asked = np.zeros(people, bool)  # for this round
    for r in range(rounds):
        # Chosen at the start of the round, for the next one. Those who send now count as received
        expected = np.where(asked | due[r], r, last)
        order = np.lexsort((np.arange(people), expected, ~heard[r - 1] if r else np.zeros(people, bool), due[r + 1]))
        chosen = np.zeros(people, bool)
        chosen[order[:names]] = True
        # The names for this round came with the news of the round before. Newer news have replaced them
        aware = (known[r] == r - 1) | ((known[r] == r) & (known[r - 1] >= r - 1)) if r else False
        received[r] = (due[r] | asked & aware) & heard[r]
        last = np.where(received[r], r, last)
        asked = chosen
    return received


def round_s(cfg, bands, order, sizes):
    radios = [b.radio for b in bands]
    out_s, back_s, free_s = (turn_time_s(cfg, radios, sizes[k]) for k in ("out_bytes", "back_bytes", "map_bytes"))
    outs = np.sum(np.bincount(order) > 1)
    return outs * out_s + (len(order) - outs) * back_s + free_s


def follow(job):
    cfg, name, candidate, seed = job
    scenario = cfg["status_scenarios"][name]
    bands, route, relays_m, next_m, team, _ = tunnel(cfg, scenario, candidate, seed)
    trials, rounds, warm_up = (cfg[f"status_{k}"] for k in ("trials", "rounds", "rounds_before"))
    rng, _, kinds, margins, alive, _ = network_after_loss(
        cfg, bands, route, relays_m, next_m, team, trials, scenario["lost"], 14)
    chain = Chain(cfg, bands, margins, kinds, alive, rng)
    n, relays = len(kinds), len(relays_m)
    path = connected(margins, alive, np.zeros(trials, int), 0)[:, relays:]
    heard, known = np.zeros((rounds, trials, n - relays), bool), np.zeros((rounds, trials, n - relays), int)
    none, quiet = np.zeros((trials, n, 1), bool), np.full((trials, n, 1), np.inf)
    for r in range(rounds):
        heard[r] = chain.run_round(none, quiet, none)[2][:, relays:]
        known[r] = chain.known_at_turn[0, :, relays:] - 1
    rows = []
    for option, settings in cfg["status_options"].items():
        intervals, periods = [], []
        for t in range(trials):
            period_s = round_s(cfg, bands, chain.order[t], settings)
            received = follow_statuses(heard[:, t], known[:, t], settings["turns"], settings["names"])
            periods.append(period_s)
            for p in np.flatnonzero(path[t]):
                at = np.flatnonzero(received[warm_up:, p])
                # An interval still open at the end counts with the time passed so far, if it is the longest
                gaps = np.diff(at).tolist() or [rounds - warm_up]
                if len(at) and rounds - warm_up - at[-1] > max(gaps):
                    gaps.append(rounds - warm_up - at[-1])
                intervals.append([g * period_s for g in gaps])
        rows.append({"scenario": name, "candidate": candidate, "option": option, "seed": seed, "relays": relays - 1,
                     "round_s": max(periods), "people": int(path.size), "intervals_s": intervals})
    return rows


def summarise(cfg, rows):
    limit = cfg["status_limit_s"]
    print(f"\nintervals between two statuses, people with a path | s: median, 99 %, max | over {limit} s, "
          f"and in the worst tunnel | share of the time with a status older than {limit} s | longest round s")
    for (name, option), some in groups(rows, "scenario", "option").items():
        tunnels = [np.concatenate(r["intervals_s"]) for r in some]
        values = np.concatenate(tunnels)
        late = np.maximum(values - limit, 0).sum() / values.sum()
        print(f"{name:48} {option:28} {len(values):6} | " + " ".join(f"{np.percentile(values, q, method='higher'):6.1f}" for q in (50, 99, 100))
              + f" | {100 * np.mean(values > limit):6.2f} % {100 * max(np.mean(t > limit) for t in tunnels):6.2f} % | "
              f"{100 * late:5.2f} % | {max(r['round_s'] for r in some):5.2f}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("output", type=Path)
    parser.add_argument("--read", action="store_true")
    args = parser.parse_args()
    cfg = load(args.config)
    cfg["traffic"] = {**cfg["traffic"], "turnaround_s": cfg["pause_s"]}
    args.output.mkdir(parents=True, exist_ok=True)
    path = args.output / "statuses.json"
    if args.read:
        return summarise(cfg, json.loads(path.read_text())["results"])
    head = run_record(cfg["run_id"])
    print(json.dumps(head))
    jobs = [(cfg, s, c, seed) for s in cfg["status_scenarios"] for c in cfg["presence_candidates"]
            for seed in range(cfg["network_seeds"])]
    with Pool() as pool:
        rows = sum(pool.imap(follow, jobs, chunksize=1), [])
    path.write_text(json.dumps({**head, "results": rows}))
    summarise(cfg, rows)


if __name__ == "__main__":
    main()
