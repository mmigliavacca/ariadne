# Experiment: the scheduled relay chain checked in OMNeT++

* **Date:** 2026-12-24
* **Plan:** [omnetpp-check](../plans/omnetpp-check.md)
* **Follows:** [relay-chain-004](relay-chain-004.md), the same check in ns-3
* **Tools:** OMNeT++ 6.3.0 with INET 4.6.0 and FLoRa 1.3.2, ns-3 3.49 with its LoRa module, see [network-simulators](../resources/network-simulators.md)
* **Kind of numbers:** simulated. LoRa 2.4 GHz, rock with 10 cm of roughness, at most 75 relays, one relay lost, 30 tunnels.

| Run | Commit | What |
|---|---|---|
| `relay-chain-012` | fec3559 | The check: exact, alarms, reports |
| `relay-chain-013` | fec3559 | Clocks at their limit, and links 10 dB worse |

All three simulators work on the same tunnels, losses, lost relays and alarms in each run.

## Result

* **The three simulators agree.** With no fading and perfect clocks, all 2400 alarms arrive in the same turn in `chain.py`, ns-3 and OMNeT++. The confirmations do too.
* **With fading and the expected clocks** the medians differ by 0.01 s, and the 99th percentiles by 0.15 s at most.
* **They fail at the same point.** Clocks of 60 and 80 ppm are fine in both network simulators. With 100 ppm and 50 µs the 99th percentile is 16 s to 17 s in both, over the 10 s of PER-01.
* **No conclusion changes.** Ordinary ±20 ppm crystals are enough.

## The check

Latency and confirmation: median / 99th percentile / maximum.

| Scenario | Quantity | `chain.py` | ns-3 | OMNeT++ |
|---|---|---|---|---|
| Exact, 4 people | Alarms in the same turn as `chain.py` | | 600 of 600 | 600 of 600 |
| Exact, 10 people, 3 alarms | Alarms in the same turn as `chain.py` | | 1800 of 1800 | 1800 of 1800 |
| Fading, 4 people | Latency | 3.1 / 5.5 / 8.2 s | 3.1 / 5.6 / 8.5 s | 3.1 / 5.5 / 8.2 s |
| Fading, 4 people | Confirmation to the sender | 4.3 / 7.0 / 9.6 s | 4.3 / 7.0 / 9.8 s | 4.3 / 6.9 / 9.6 s |
| Fading, 10 people, 3 alarms | Latency | 3.5 / 6.2 / 9.9 s | 3.5 / 6.3 / 9.9 s | 3.5 / 6.4 / 9.9 s |
| Fading, 10 people, 3 alarms | Confirmation to the sender | 5.4 / 11.4 / 12.3 s | 5.4 / 11.4 / 13.6 s | 5.4 / 11.4 / 14.3 s |
| Links 10 dB worse, 4 people | False "silent for 3 rounds" reports in 0.9 missions | 47 | 48 | 44 |
| Links 10 dB worse, 4 people | Lost relay reported after, median / maximum | 3 / 3 rounds | 3 / 4 rounds | 3 / 4 rounds |

All alarms arrive within 30 s. No messages overlap in either network simulator. The counts of false reports differ less than chance allows: two standard deviations are 14.

## Clocks at their limit

99th percentile of the alarm latency, 10 people and 3 alarms unless stated.

| Clock error, timestamp error | `chain.py` | ns-3 | OMNeT++ |
|---|---|---|---|
| 40 ppm, 15 µs (expected), 4 people, links 10 dB worse | 8.4 s | 7.8 s | 8.3 s |
| 60 ppm, 15 µs | 6.2 s | 6.3 s | 6.4 s |
| 80 ppm, 15 µs | 6.2 s | 6.3 s | 6.4 s |
| 100 ppm, 50 µs, 4 people | 6.0 s | **17 s** | **16 s** |
| 100 ppm, 50 µs | 6.9 s | **17 s** | **17 s** |
| 400 ppm, 15 µs (control): alarms in 30 s | 97 % | 73 % | 79 % |

Bold is over PER-01. `chain.py` ignores that a node with a bad clock listens at the wrong moment, as found in [relay-chain-004](relay-chain-004.md). The control shows that both simulators see messages that overlap: about 12 000 receptions lost in each. They lose different shares of alarms, perhaps because their rules for overlaps differ. This was not checked, and such clocks are not usable anyway.

## What this check adds

* The radio, the medium and the engine of OMNeT++ share no code with ns-3 or with `chain.py`. The rules of a node were written again too.
* **FLoRa could not be used as it is.** It takes every message as 20 bytes long, and starts receiving messages under the sensitivity. Our module replaces both. Anybody who uses FLoRa for messages of another size gets the wrong airtime.
* From now on, one network simulator is enough. ns-3 is the better one to keep: it has no limit on commercial use, and on these cases it is much faster.

## Limits

* Tunnels, losses, people and fading formulas come from our simulator in all three. A wrong tunnel model would not be noticed here.
* The same author wrote the three implementations from the same rules.
* Only LoRa 2.4 GHz, with messages of 48 B and 93 B. The dual band, junctions, adding a relay, and the wait and the 99 B message of [relay-chain-006](relay-chain-006.md) were not checked here.

## Data

| File | Size | SHA-256 |
|---|---|---|
| `data/relay-chain-012/network_check.json` | 399396 B | `6be43c4781e5738f772c10e274891530d2f54cb2eef75a4d753ac6dcb45ab7dd` |
| `data/relay-chain-012/log.txt` | 5449 B | `771b2c5636bb049c1ba89ddef2b76db92975774f97f04b9962b088cb3cb4c1f8` |
| `data/relay-chain-013/network_check.json` | 548222 B | `3002b01c848afbaa7c74b19d26d4b2b29c4956fa6567dd2c39092064516e9a70` |
| `data/relay-chain-013/log.txt` | 7279 B | `67a6894e7a06bd3cb80a799edab12258294ff6a3524f3ac11887750c04937f78` |

Files are in the project's shared files.

## Reproduce

Build the simulators as in [network-simulators](../resources/network-simulators.md), then, from the repository:

```
python3 simulation/check_network.py simulation/relay_chain_omnetpp.json OUTPUT_DIR --ns3 NS3_DIR --omnetpp BUILD_DIR
```

It takes about 45 minutes on 4 cores, nearly all for OMNeT++. Run 013 uses `relay_chain_omnetpp_clocks.json`.
