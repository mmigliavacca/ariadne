# Experiment: offline reports and a junction

* **Runs:** `relay-chain-004` (commit 9b0217c, reports), `relay-chain-005` (commit ee78352, junction)
* **Date:** 2026-12-24
* **Plan:** [relay-chain-simulation](../plans/relay-chain-simulation.md), section "Addition"
* **Follows:** [relay-chain-001](relay-chain-001.md)
* **Kind of numbers:** simulated, with the same rock model and limits as relay-chain-001. They rest on PR 4 and PR 5, not merged when they were made.

## Result

* **Reports.** Two messages instead of one meet the target: no false *offline* report with normal links, and 0.1 per 8 h at most with links 10 dB worse. The others become *to check*.
* **Junction.** A side tunnel needs about the same relays as a straight one, at most 5 more. All alarms with a path arrive within 30 s, also when the relay closest to the junction is lost.

## Offline or to check

After three silent rounds. *Offline* needs an online relay one or two steps away that measured the silent one at 6 dB or more above sensitivity, and nobody near that stretch. Any other silent relay with an online one nearby is *to check*. Rock with 10 cm of roughness, 4 people at the far end:

| Links | Radio | False *offline* per 8 h | *To check* for a working relay, per 8 h | Real loss reported as *offline* | Real loss reported as *to check* only or first |
|---|---|---|---|---|---|
| Normal | A, dual band | 0 | 1.4 | 97.9 % | 2.1 % |
| Normal | D, LoRa 2.4 GHz | 0 | 0.5 | 97.5 % | 2.5 % |
| 10 dB worse | A, dual band | 0.07 | 41 | 97.5 % | 3.2 % |
| 10 dB worse | D, LoRa 2.4 GHz | 0.10 | 33 | 97.3 % | 3.1 % |

* The false rates are those with every relay working, or with one lost if higher. That applies to the two rates with links 10 dB worse.
* With normal links every real loss is reported within 14 s, as one or the other. With links 10 dB worse the 99th percentile is the same, and one loss in 3000 took 35 s with D.
* The threshold hardly matters: 3 dB, 6 dB and 10 dB give the same false reports within 0.03 per 8 h.
* *To check* is frequent when links get worse. It should be shown on the map of the network, without an alarm sound.
* Zero over 30 missions means fewer than about 0.1 per mission, at 95 % confidence, if reports are independent. They come from only 30 tunnels.
* The simulation knows the mean signal and the closest relay of each person exactly. Real devices measure both with an error.

## A side tunnel at 90°

Trunk of 3000 m, then 2000 m of main tunnel straight on and 2000 m of side tunnel. 100 tunnels for the relays, 30 of them for the alarms.

| Walls | Radio | Relays in all, median / 90 % | Side tunnel against the same length of main tunnel: median / 90 % / maximum | Any single relay can be lost |
|---|---|---|---|---|
| Rock, 10 cm | A, dual band | 42 / 64 | +0 / +2 / +4 | in all tunnels |
| Rock, 10 cm | D, LoRa 2.4 GHz | 42 / 65 | +1 / +2 / +4 | in all tunnels |
| Concrete | A, dual band | 19 / 22 | +0 / +3 / +4 | in all tunnels |
| Concrete | D, LoRa 2.4 GHz | 20 / 22 | +1 / +3 / +5 | in all tunnels |

The best place for the first extra relay is the crossing itself, where it sees both tunnels.

Time from the alarm to the entrance with one relay lost, 99th percentile / maximum, rock:

| Team | Lost relay | A, dual band | D, LoRa 2.4 GHz |
|---|---|---|---|
| 2 + 2 people, 1 alarm | any | 6.5 s / 11.9 s | 6.6 s / 11.5 s |
| 2 + 2 people, 1 alarm | closest to the junction | 6.5 s / 8.3 s | 6.8 s / 8.3 s |
| 5 + 5 people, 3 alarms | any | 7.2 s / 10.8 s | 7.2 s / 14.2 s |
| 5 + 5 people, 3 alarms | closest to the junction | 7.2 s / 9.6 s | 7.9 s / 14.2 s |

PER-01 and PER-02 are met. Of 96 000 alarms, 149 had no path and are left out, and 43 took more than 10 s. In concrete the 99th percentile is 3.3 s at most.

Relays were not limited to 75 here: 5 or 6 rock tunnels out of 100 needed more, up to 141. Their longer rounds are included in the times.

## Limits

* The opening of the junction adds no loss to the straight path. This is optimistic: no measurement was used for it.
* Corner losses come from three measured sites in wider tunnels. How well 2.4 GHz turns a corner remains uncertain, see [rock-model-001](rock-model-001.md).
* One junction only, at 90°. Bends of less than 90°, clock errors and interference are not included.
* The side tunnel is always equipped after the main one. Relays placed in both at the same time are not simulated.

## Data

| File | Size | SHA-256 |
|---|---|---|
| `data/relay-chain-004/presence.json` | 1017834 B | `b31ccea658c22de98d4a19cb553fff40aa34a30e0ae86aa743ef3c3448e293f2` |
| `data/relay-chain-005/fork.json` | 3924566 B | `d060ade9c1bc0c5cf017a2bdb81734ca3ddb637f1737a77833a0970cef689f91` |

Files are in the project's shared files.

## Reproduce

```
pip install -r simulation/requirements.txt
python3 simulation/run_chain.py simulation/relay_chain_reports.json OUTPUT_DIR --steps presence
python3 simulation/fork.py simulation/relay_chain_fork.json OUTPUT_DIR
```

About 13 and 4 minutes on 4 cores.
