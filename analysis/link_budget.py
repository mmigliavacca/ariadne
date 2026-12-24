"""First screening of radio technologies: usable distance, airtime, latency, energy, score.

Uses the tunnel loss of tunnel_loss.py, with the same limits. No random part.
Usage: python3 analysis/link_budget.py analysis/technology_screening.json
"""

import json
import math
import sys

from tunnel_loss import antenna_loss_db, slope_db_per_m

DIPOLE_GAIN_DBI = 2.15
CASES = {"clear": (0, 0), "person": (0, 1), "corner": (1, 0), "corner+person": (1, 1)}


def lora_airtime_s(payload_bytes, spreading_factor, bandwidth_hz, coding_rate=1, preamble_symbols=8):
    """Semtech formula for SF7 to SF12, explicit header, CRC on, no low data rate optimisation."""
    bits = 8 * payload_bytes - 4 * spreading_factor + 28 + 16
    payload_symbols = 8 + max(math.ceil(bits / (4 * spreading_factor)) * (coding_rate + 4), 0)
    return (preamble_symbols + 4.25 + payload_symbols) * 2**spreading_factor / bandwidth_hz


def interpolate_log(frequency_hz, points_by_mhz):
    """Straight line in log frequency between two measured points, also used just outside them."""
    (f1, y1), (f2, y2) = ((float(f) * 1e6, y) for f, y in points_by_mhz.items())
    return y1 + (y2 - y1) * math.log(frequency_hz / f1) / math.log(f2 / f1)


def usable_distance_m(budget_db, slope):
    """Zero when the fixed losses alone already use up the budget."""
    return max(budget_db, 0) / slope


def environments(cfg, frequency_hz):
    """Slope in dB/m and tunnel section for each environment."""
    t = cfg["tunnel"]
    for name, walls in cfg["walls"].items():
        yield name, t["width_m"], t["height_m"], slope_db_per_m(
            frequency_hz, t["width_m"], t["height_m"], t["rel_permittivity"], "vertical", walls)
    mine = cfg["measured_mine"]
    log_slope = {f: math.log(s / 100) for f, s in mine["slope_db_per_100m"].items()}
    yield "measured mine", mine["width_m"], mine["height_m"], math.exp(interpolate_log(frequency_hz, log_slope))


def distances_m(cfg, cand, corner_loss_db, fade_margin_db):
    """Usable distance by environment, then by case."""
    f = cand["frequency_hz"]
    result = {}
    for env, width_m, height_m, slope in environments(cfg, f):
        budget = (cand["eirp_dbm"] - DIPOLE_GAIN_DBI - cand["sensitivity_dbm"]
                  - 2 * antenna_loss_db(f, width_m, height_m) - cfg["device_loss_db"] - fade_margin_db)
        result[env] = {
            case: usable_distance_m(
                budget - corner * interpolate_log(f, corner_loss_db) - person * cfg["body_loss_db"], slope)
            for case, (corner, person) in CASES.items()}
    return result


def airtime_s(cfg, cand):
    airtime = cand["airtime_s"]
    if isinstance(airtime, dict):
        return lora_airtime_s(cfg["traffic"]["packet_bytes"], *airtime["lora"])
    return airtime


def distance_table(cfg, corner_name, fade_margin_db):
    """Usable distances of every candidate, and of every combination at its best band."""
    table = {c["name"]: distances_m(cfg, c, cfg["corner_loss_db"][corner_name], fade_margin_db)
             for c in cfg["candidates"]}
    for name, parts in cfg["combined"].items():
        table[name] = {env: {case: max(table[p][env][case] for p in parts) for case in CASES}
                       for env in table[parts[0]]}
    return table


def network_load(cfg, cand):
    """Airtime, alarm latency, channel use and relay energy, for each team size."""
    traffic = cfg["traffic"]
    airtime = airtime_s(cfg, cand)
    hop_time = cand["hop_time_s"] or airtime + traffic["turnaround_s"]
    first = traffic["hops"] * hop_time
    flood = (traffic["hops"] + 2 * (traffic["transmissions"] - 1)) * hop_time
    sizes, interval = traffic["team_sizes"], traffic["status_interval_s"]
    duty = [100 * n * traffic["transmissions"] * airtime / interval for n in sizes]
    power = cand["rx_power_w"] + cfg["controller_power_w"] + cand["tx_power_w"] * duty[-1] / 100
    return {"airtime_s": airtime, "latency_s": (first, first * traffic["transmissions"]),
            "channel_percent": [100 * n * flood / interval for n in sizes], "duty_percent": duty,
            "power_w": power, "battery_h": cfg["battery_wh"] / power}


def points(value, limits, smaller_is_better):
    """3 points for the best limit, then 2 and 1, otherwise 0."""
    met = [value <= x if smaller_is_better else value >= x for x in limits]
    return 3 - met.index(True) if True in met else 0


def scores(cfg, table, loads):
    """Points from 0 to 3 for each criterion. Links count the environments, out of 3, that meet the target."""
    rule = cfg["score"]
    for name, judged in rule["judged"].items():
        parts = [loads[p] for p in cfg["combined"].get(name, [name])]
        envs = table[name].values()
        yield name, {
            "corner": sum(e["corner+person"] >= rule["corner_target_m"] for e in envs),
            "straight": sum(e["person"] >= rule["straight_target_m"] for e in envs),
            # Status uses the faster band of a combination, and both receivers stay on
            "channel": points(min(p["channel_percent"][-1] for p in parts), rule["channel_use_limits_percent"], True),
            "battery": points(cfg["battery_wh"] / sum(p["power_w"] for p in parts), rule["battery_limits_h"], False),
            **judged}


def main(path):
    with open(path) as file:
        cfg = json.load(file)
    print("run", cfg["run_id"])
    for corner_name, margin in cfg["settings"]:
        print(f"\nusable distance in m, {corner_name}, fade margin {margin} dB, cases {' / '.join(CASES)}")
        for name, envs in distance_table(cfg, corner_name, margin).items():
            print(f"{name:36}", " | ".join(
                f"{env}: " + " / ".join(f"{d:.0f}" for d in cases.values()) for env, cases in envs.items()))

    traffic = cfg["traffic"]
    loads = {c["name"]: network_load(cfg, c) for c in cfg["candidates"]}
    print(f"\nairtime ms, alarm latency over {traffic['hops']} hops in s (one / {traffic['transmissions']} "
          f"transmissions per hop), channel time used and relay duty cycle in % for teams of "
          f"{traffic['team_sizes']}, relay power in mW, battery life in h")
    for c in cfg["candidates"]:
        r = loads[c["name"]]
        print(f"{c['name']:36} {1000 * r['airtime_s']:6.1f}  {r['latency_s'][0]:5.1f} / {r['latency_s'][1]:5.1f}"
              f"  channel {r['channel_percent'][0]:5.1f} {r['channel_percent'][1]:5.1f}"
              f"  duty {r['duty_percent'][0]:4.1f} {r['duty_percent'][1]:4.1f} (limit {c['duty_limit']})"
              f"  {1000 * r['power_w']:5.0f} mW  {r['battery_h']:4.0f} h")

    weights = cfg["score"]["weights"]
    print("\npoints for", ", ".join(weights), "| total with weights, total with equal weights, % of maximum")
    for corner_name, margin in cfg["settings"]:
        print(f"{corner_name}, fade margin {margin} dB")
        for name, s in scores(cfg, distance_table(cfg, corner_name, margin), loads):
            weighted = sum(w * s[k] for k, w in weights.items()) / (3 * sum(weights.values()))
            equal = sum(s[k] for k in weights) / (3 * len(weights))
            print(f"  {name:36}", *(s[k] for k in weights), f"| {100 * weighted:3.0f} {100 * equal:3.0f}")


if __name__ == "__main__":
    main(sys.argv[1])
