"""How long a message takes to reach the entrance, as each person's device can measure it.

The entrance answers with one bit for each person: heard in the round before. The turns give the moment
in that round. See docs/plans/hundred-relays.md.
"""

import argparse
import json
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from chain import Chain, network_after_loss
from record import run_record
from run import load
from run_chain import groups, tunnel

HOLD_S = 60  # the device shows the longest time of the last minute
ANSWERS = ("in every message", "only in the messages out")


def usual_arrival_s(chain, person):
    """When the entrance hears of a person in each trial if nothing is lost, from the map alone."""
    times_s = []
    for trial, relay_map in enumerate(chain.maps):
        node = person
        while relay_map.parent[node]:
            node = relay_map.parent[node]
        order = chain.order[trial]
        sent = np.flatnonzero(order == person)[0]
        times_s.append(chain.ends_s[trial, sent:][order[sent:] == node][0])
    return np.array(times_s)


def shown_s(sent_s, arrival_s, told_s, now_s):
    """What the device shows at now_s: the longest time in the last minute, or the time since a message still waiting.

    One value for each round: when the person's message left, when it or a later one arrived, and when the
    device was told. told_s is infinite if the device never was.
    """
    known = told_s <= now_s
    waiting = sent_s[(sent_s <= now_s) & ~known]
    recent = known & (told_s > now_s - HOLD_S)
    # The answer to the two newest messages may still be on its way: beyond a lost relay it takes a round more
    values = np.r_[(arrival_s - sent_s)[recent], now_s - waiting[:-2]]
    return values.max() if len(values) else np.nan


def follow(sent_s, arrived_s, known):
    """What the device of one person learns, for each round.

    arrived_s: from the map, infinite when the message was lost. known: latest round of the entrance known to the
    device in its own turn of each round. The entrance says in round r + 1 what it heard in round r.
    Returns when each message, or a later one that repeats it, is known to have arrived, and when the device
    learns it.
    """
    seen_s, told_s = np.full((2, len(sent_s)), np.inf)
    for r in reversed(range(len(sent_s))):
        told = np.flatnonzero(known == r + 1)
        if np.isfinite(arrived_s[r]) and len(told):
            seen_s[r], told_s[r] = arrived_s[r], sent_s[told[0]]
        elif r + 1 < len(sent_s):
            seen_s[r], told_s[r] = seen_s[r + 1], told_s[r + 1]
    return seen_s, told_s


def measure(job):
    cfg, name, candidate, seed = job
    scenario = cfg["arrival_scenarios"][name]
    bands, route, relays_m, next_m, team, _ = tunnel(cfg, scenario, candidate, seed)
    trials, rounds, before = cfg["arrival_trials"], cfg["arrival_rounds"], cfg["arrival_rounds_before"]
    rng, _, kinds, margins, alive, _ = network_after_loss(
        cfg, bands, route, relays_m, next_m, team, trials, scenario["lost"], 12)
    chain = Chain(cfg, bands, margins, kinds, alive, rng)
    n, relays, rows = len(kinds), len(relays_m), np.arange(trials)
    people = np.arange(relays, n)
    first = np.array([[np.flatnonzero(order == p)[0] for p in people] for order in chain.order])
    sent = np.take_along_axis(chain.starts_s, first, 1)
    usual = np.stack([usual_arrival_s(chain, p) for p in people], 1)
    # Everybody presses the button once, in the same round. The bits don't disturb each other
    press = rng.random((trials, len(people))) * chain.round_s[:, None]
    none = np.full((trials, n, len(people)), np.inf)
    raised = none.copy()
    raised[:, people, np.arange(len(people))] = press
    alarms, confirmed = np.zeros((2, trials, n, len(people)), bool)
    alarm_s = np.full((trials, len(people)), np.inf)
    arrivals = np.full((rounds, trials, len(people)), np.inf)
    known = np.zeros((len(ANSWERS), rounds, trials, len(people)), int)
    for r in range(rounds):
        late = none if r < before else raised - (r - before) * chain.round_s[:, None, None]
        learnt = chain.run_round(alarms, late, confirmed)[0][:, 0]
        new = np.isfinite(learnt) & (learnt >= 0) & np.isinf(alarm_s)
        alarm_s[new] = (learnt + r * chain.round_s[:, None])[new]
        arrivals[r] = chain.arrival_s[:, people]
        known[:, r] = chain.known_at_turn[:, :, people] - 1  # rounds counted from 0, as here
    result = []
    for t in rows:
        period_s = chain.round_s[t]
        start_s = np.arange(rounds) * period_s
        for p in range(len(people)):
            sent_s = start_s + sent[t, p]
            arrived_s = np.where(np.isfinite(arrivals[:, t, p]), start_s + usual[t, p], np.inf)
            press_s = start_s[before] + press[t, p]
            wait = np.flatnonzero(sent_s >= press_s)[0]
            lost = np.isinf(arrivals[:-1, t, p])
            answers = [follow(sent_s, arrived_s, k[:, t, p]) for k in known]
            result.append({
                "round_s": period_s, "lost": int(lost.sum()),
                "late": [int((k[:, t, p] < np.arange(rounds)).sum()) for k in known],
                "one_message_s": (arrivals[:, t, p] - sent[t, p])[np.isfinite(arrivals[:, t, p])],
                "map_error_s": (arrivals[:, t, p] - usual[t, p])[np.isfinite(arrivals[:, t, p])],
                "shown_s": [shown_s(sent_s, *a, press_s) for a in answers],
                "press_to_turn_s": sent_s[wait] - press_s, "alarm_s": alarm_s[t, p] - sent_s[wait]})
    return {"scenario": name, "candidate": candidate, "seed": seed, "relays": relays - 1,
            "people": [{k: v.tolist() if isinstance(v, np.ndarray) else v for k, v in r.items()} for r in result]}


def summarise(rows):
    def spread(values):
        values = np.where(np.isfinite(values), values, 999)
        return " ".join(f"{np.percentile(values, q, method='higher'):6.2f}" for q in (1, 50, 99, 100))
    print("\ntimes in s: 1 %, median, 99 %, max. 999: never")
    for (name, candidate), some in groups(rows, "scenario", "candidate").items():
        people = [p for r in some for p in r["people"]]
        rounds = sum(p["lost"] + len(p["one_message_s"]) for p in people)
        one, error = (np.concatenate([p[k] for p in people]) for k in ("one_message_s", "map_error_s"))
        round_s, wait, alarm = (np.array([p[k] for p in people]) for k in ("round_s", "press_to_turn_s", "alarm_s"))
        print(f"{name}, {candidate}: {len(people)} people, up to {max(r['relays'] for r in some)} relays, "
              f"round up to {round_s.max():.2f} s")
        print(f"  messages that did not arrive in their round: {100 * sum(p['lost'] for p in people) / rounds:.2f} %")
        print(f"  from sending to arrival            {spread(one)}")
        print(f"  the same, less the time of the map {spread(error)}")
        print(f"  alarm, from the button to arrival  {spread(wait + alarm)}")
        for k, how in enumerate(ANSWERS):
            # The time shown counts from the turn before, so that it covers a button pressed at any moment
            shown = np.array([p["shown_s"][k] for p in people]) + round_s
            print(f"  answers {how}: late {100 * sum(p['late'][k] for p in people) / rounds:.2f} %, "
                  f"shown {spread(shown)}, alarm not later than shown {100 * np.mean(wait + alarm <= shown):.2f} %")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("output", type=Path)
    parser.add_argument("--read", action="store_true")
    args = parser.parse_args()
    cfg = load(args.config)
    cfg["traffic"] = {**cfg["traffic"], "turnaround_s": cfg["pause_s"]}
    args.output.mkdir(parents=True, exist_ok=True)
    path = args.output / "arrival.json"
    if args.read:
        return summarise(json.loads(path.read_text())["results"])
    head = run_record(cfg["run_id"])
    print(json.dumps(head))
    jobs = [(cfg, s, c, seed) for s in cfg["arrival_scenarios"] for c in cfg["presence_candidates"]
            for seed in range(cfg["network_seeds"])]
    with Pool() as pool:
        rows = pool.map(measure, jobs, chunksize=1)
    path.write_text(json.dumps({**head, "results": rows}))
    summarise(rows)


if __name__ == "__main__":
    main()
