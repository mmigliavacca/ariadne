"""Battery life of relays and worn devices with one 18650 cell, from the turns of the protocol.

Usage: python3 simulation/battery.py simulation/battery.json OUTPUT_DIR
No random part. See docs/plans/battery-and-collecting.md.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from chain import packet_airtime_s, round_period_s, turn_time_s
from collecting import line
from record import run_record
from run import load
from turns import BASE, PEOPLE, turns


def use_of_time(cfg, radios, relay_map):
    """Length of a round, then for each node the time it sends on each radio and the time it has to listen."""
    chain, power = cfg["chain"], cfg["power"]
    order = turns(relay_map)
    out_s, back_s = (turn_time_s(cfg, radios, chain[k]) for k in ("out_bytes", "back_bytes"))
    seen, sent, lengths = set(), [], []
    for node in order:
        kind = "back_bytes" if node in seen or not relay_map.children[node] else "out_bytes"
        seen.add(node)
        sent.append((node, chain[kind]))
        lengths.append(back_s if kind == "back_bytes" else out_s)
    round_s = round_period_s(cfg, radios, np.array(order), sum(lengths) + back_s)
    sending_s = {n: [sum(packet_airtime_s(cfg, r, size) for m, size in sent if m == n) for r in radios]
                 for n in relay_map.parent}
    window_s = 2 * power["guard_s"] - cfg["traffic"]["turnaround_s"]  # a turn already includes the pause
    listening_s = {n: back_s + 2 * power["guard_s"]
                   + sum(length + window_s for (m, _), length in zip(sent, lengths) if m in relay_map.neighbours(n))
                   for n in relay_map.parent}
    return round_s, sending_s, {n: min(s, round_s - max(sending_s[n])) for n, s in listening_s.items()}


def average_power_w(cfg, radios, sending_s, listening_s, round_s, extras):
    """From the cell, so with the losses of the converter."""
    power = cfg["power"]
    total = cfg["controller_power_w"] + sum(power[e] for e in extras)
    for radio, on_air_s in zip(radios, sending_s):
        receiving_w = radio["rx_power_w"] + (power["amplifier_rx_w"] if radio["duty_limit"] else 0)
        total += (receiving_w * np.minimum(listening_s, round_s - on_air_s) + radio["tx_power_w"] * on_air_s) / round_s
    return total / power["converter_efficiency"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cfg = load(args.config)
    cfg["traffic"] = {**cfg["traffic"], "turnaround_s": cfg["pause_s"]}
    args.output.mkdir(parents=True, exist_ok=True)
    head = run_record(cfg["run_id"])
    print(json.dumps(head))
    cells = cfg["cells_wh"]
    print(f"{'network':22} {'radio':18} {'node':24} {'listens':14} {'sends':>6} {'power':>8}  hours: {', '.join(cells)}")
    rows = []
    for relays, people in cfg["networks"]:
        relay_map = line(relays, people)
        middle = max(relays // 2, 1)
        nodes = [("ordinary relay", middle, cfg["relay_extras"]), ("relay with the team", relays, cfg["relay_extras"]),
                 ("worn device", PEOPLE[0], cfg["worn_extras"])]
        for name in cfg["compared"]:
            radios = [cfg["radios"][r] for r in cfg["candidates"][name]]
            round_s, sending_s, needed_s = use_of_time(cfg, radios, relay_map)
            for label, node, extras in nodes:
                for listens, listening_s in (("all the time", round_s), ("when needed", needed_s[node])):
                    watts = average_power_w(cfg, radios, sending_s[node], listening_s, round_s, extras)
                    share = max(sending_s[node]) / round_s
                    hours = {c: wh / watts for c, wh in cells.items()}
                    rows.append({"relays": relays, "people": people, "radio": name, "node": label, "listens": listens,
                                 "round_s": round_s, "sending_share": share, "power_w": watts, "hours": hours})
                    print(f"{relays:3} relays, {people:2} people {name:18} {label:24} {listens:14} {100 * share:5.1f}% "
                          f"{1000 * watts:5.0f} mW  {' '.join(f'{h:5.0f}' for h in hours.values())}")
    (args.output / "battery.json").write_text(json.dumps({**head, "results": rows}))


if __name__ == "__main__":
    main()
