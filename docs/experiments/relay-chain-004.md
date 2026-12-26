# Experiment: the scheduled relay chain checked in ns-3

* **Date:** 2026-12-24
* **Plan:** [ns3-check](../plans/ns3-check.md)
* **Follows:** [relay-chain-003](relay-chain-003.md)
* **Tools:** ns-3 3.49 with its LoRa module, see [network-simulators](../resources/network-simulators.md)
* **Kind of numbers:** simulated. LoRa 2.4 GHz, rock with 10 cm of roughness, at most 75 relays, one relay lost, 30 tunnels.

| Run | Commit | What |
|---|---|---|
| `relay-chain-007` | 9b78c92 | The check: exact, alarms, reports |
| `relay-chain-008` | 9b78c92 | Alarms of run 002 again, after a correction in `chain.py` |
| `relay-chain-009` | 64d6988 | Control with clocks ten times worse |
| `relay-chain-010` | d85de8b | Stress case of the clocks, and links 10 dB worse |
| `relay-chain-011` | 24a7d52 | Clocks of 60 ppm and 80 ppm |

## Result

* **The two simulators agree.** With no fading and perfect clocks, all 2400 alarms arrive in the same turn. With fading and the expected clocks, medians differ by 0.01 s and 99th percentiles by 0.12 s at most. With links 10 dB worse the 99th percentiles differ by 0.6 s, within the 1 s allowed by the plan.
* **Every node can decide alone.** In ns-3 it knows only the map, its clock and the bytes it receives. The content needed fits in the 48 B and 93 B messages.
* **Clocks: fine up to 80 ppm, not in the stress case.** With 100 ppm and 50 µs, `chain.py` found the requirements met. In ns-3 they are not.

## The check

| Scenario | Quantity | `chain.py` | ns-3 |
|---|---|---|---|
| Exact, 4 people | Alarms in the same turn | | 600 of 600 |
| Exact, 10 people, 3 alarms | Alarms in the same turn | | 1800 of 1800 |
| Fading, 4 people | Latency: median / 99th percentile / maximum | 3.2 / 5.5 / 8.2 s | 3.1 / 5.6 / 8.5 s |
| Fading, 10 people, 3 alarms | Latency: median / 99th percentile / maximum | 3.5 / 6.2 / 9.9 s | 3.5 / 6.3 / 9.9 s |
| Links 10 dB worse | False reports of silent relays, in 0.9 missions of 8 h | 47 | 48 |

* All alarms with a path arrive within 30 s in both, and no messages overlap in ns-3.
* With links 10 dB worse, added in run 010, the 99th percentile of the alarms is 8.4 s in `chain.py` and 7.8 s in ns-3.
* A lost relay is reported after 3 silent rounds, in one of 90 cases 4 in ns-3.

## Worse clocks

10 people, 3 alarms, pause of 2 ms, ns-3 listening from 1.5 ms before to 1.5 ms after the expected start:

| Clock error, timestamp error | 99th percentile, `chain.py` | 99th percentile, ns-3 | In 30 s, ns-3 |
|---|---|---|---|
| 40 ppm, 15 µs (expected) | 6.2 s | 6.3 s | 100 % |
| 60 ppm, 15 µs | 6.2 s | 6.3 s | 100 % |
| 80 ppm, 15 µs | 6.2 s | 6.3 s | 100 % |
| 100 ppm, 50 µs (stress) | 6.9 s | **17 s** | 100 % |
| 400 ppm, 15 µs (control) | not delivered | not delivered | 73 % |

`chain.py` counts only overlaps. In ns-3 a node with a bad clock also listens at the wrong moment and misses the message. So the statement in relay-chain-003 that the stress case meets the requirements is wrong, and is corrected there. The conclusion for ordinary ±20 ppm crystals holds: they are 59 ppm slow at worst at 0 °C, from the limits of the datasheet used.

## Correction in our simulator

`chain.py` put an alarm raised during a transmission in that same message. It has to wait for the next round. With the correction, run 008 against run 002, the 99th percentile grows by 0.1 s at most. No conclusion changes.

## Limits

* Tunnels, losses, people and fading formulas come from our simulator in both cases. A wrong tunnel model would not be noticed here.
* Only LoRa 2.4 GHz was checked, not the dual band, junctions or adding a relay.
* The LoRa module does not simulate the receiver symbol by symbol. The timestamp error is still taken from other papers.
* The same author wrote both implementations from the same rules, so a misunderstanding of the rules could be in both.

## Data

| File | Size | SHA-256 |
|---|---|---|
| `data/relay-chain-007/ns3_check.json` | 307394 B | `01bec79b60b4a4beecadc5252e8224c93ad5e1e5933f58b03dddbf0bdbe51f0e` |
| `data/relay-chain-007/summary.txt` | 2852 B | `aa0ecf073f00f77ea8a188310b88d3463e8890f3fcfc007ab5edd06392602c6d` |
| `data/relay-chain-008/alarms.json` | 7778688 B | `0e170af2770663b57657f2849715b75411a6befde7fd670478c76f79d546fba1` |
| `data/relay-chain-008/summary.txt` | 6961 B | `d69344eaa05763962b5b1f4637f7462da7fb2da75442481cc98b3add5f03bf56` |
| `data/relay-chain-009/ns3_check.json` | 31964 B | `19f65901e7cb0588946efc0265dd8224462a6ecb493dc61b7df3bffaf421fc16` |
| `data/relay-chain-009/summary.txt` | 955 B | `7fae1531e736317957ccb18080075c5d554c75e214c7691e0fa9ab72103c458f` |
| `data/relay-chain-010/ns3_check.json` | 206663 B | `fde3aa7de06e65efce5bb7e246851902c7c85c91e48655de1fc7faae869840e7` |
| `data/relay-chain-010/summary.txt` | 1980 B | `9a5bdf1d2a2ec4f80210168ec609ece781bb081f510375e3a751ef52d595d94b` |
| `data/relay-chain-011/ns3_check.json` | 240303 B | `8ad3ed992059d1a8f27554c41204b3e9f973b1dce796b1f5ccf9c384f4efb19b` |
| `data/relay-chain-011/summary.txt` | 1952 B | `dffc0c780453dc33b7c8955159684dddb55987fb48580c41b400cbdf43757b1d` |

Files are in the project's shared files.

## Reproduce

Build ns-3 as in [network-simulators](../resources/network-simulators.md), then, from the repository:

```
python3 simulation/check_network.py simulation/relay_chain_ns3.json OUTPUT_DIR --ns3 NS3_DIR
python3 simulation/run_chain.py simulation/relay_chain_fixed.json OUTPUT_DIR --steps alarms
```

The first takes about 5 minutes on 4 cores, the second about 8. Runs 009, 010 and 011 use `relay_chain_ns3_control.json`, `relay_chain_ns3_stress.json` and `relay_chain_ns3_cold.json` with the first command.
