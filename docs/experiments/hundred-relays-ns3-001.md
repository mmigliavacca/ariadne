# Experiment: 100 relays checked in ns-3

* **Run:** `hundred-relays-004` (commit eccafba), 2026-12-26
* **Plan:** [ns3-check](../plans/ns3-check.md#again-with-100-relays-2026-12-26)
* **Follows:** [relay-chain-004](relay-chain-004.md) and [statuses-001](statuses-001.md)
* **Tools:** ns-3 3.49 with its LoRa module, see [network-simulators](../resources/network-simulators.md)
* **Kind of numbers:** simulated. LoRa 2.4 GHz, 30 rock tunnels, up to 100 relays, one lost, messages of 58 B and 120 B.

## Result

**ns-3 agrees with our simulator** also with 100 relays and the messages of today. With no fading and perfect clocks, all 2397 alarms arrive in the same turn. With fading and clocks of ±40 ppm the medians differ by 0.03 s at most, and the 99th percentiles by 0.4 s at most.

Latency: median / 99th percentile / maximum.

| Scenario | `chain.py` | ns-3 |
|---|---|---|
| Exact, 4 people: alarms in the same turn | | 599 of 599 |
| Exact, 10 people, 3 alarms: alarms in the same turn | | 1798 of 1798 |
| 4 people | 3.9 / 8.2 / 8.8 s | 3.9 / 8.4 / 9.9 s |
| 10 people, 3 alarms | 4.3 / 8.8 / 13.6 s | 4.3 / 8.9 / 13.6 s |
| The same, links 10 dB worse | 4.3 / 11.4 s / 2 of 1729 not in 30 s | 4.3 / 11.0 s / 1 of 1729 not in 30 s |
| 10 people, 3 alarms, 15 cm | 6.0 / 9.6 / 40.9 s | 6.0 / 9.6 / 35.0 s |
| 4 people, links 10 dB worse: false reports of silent relays in 1.2 missions of 8 h | 40 | 45 |

* **Fewer alarms than in [statuses-001](statuses-001.md#alarms)**, 20 trials for each tunnel instead of 100, so the 99th percentiles are a little different there: 9.2 s against 8.8 s with 10 people.
* **No messages overlap** among more than 8 million.
* **PER-01 is met,** except with links 10 dB worse, as already known.

## Limits

Those of [relay-chain-004](relay-chain-004.md#limits). Tunnels, losses and fading come from our simulator, so a wrong tunnel model would not be noticed. Junctions, and a relay that enters or is collected, are not checked.

## Data

| File | Size, B | SHA-256 |
|---|---|---|
| `data/hundred-relays-004/log.txt` | 4310 | `593f25d3c444139bd3043d4a598a9b91037696337d9d4323359234cb80f002b3` |
| `data/hundred-relays-004/network_check.json` | 491326 | `3db4f3a4739ddeed2ae5b999115303703af09ebb7153d41d083ab4a933724ba5` |

Files are in the project's shared files.
