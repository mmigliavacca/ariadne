# Experiment: 100 relays, and the measured time to the entrance

* **Runs:** `hundred-relays-001`, `hundred-relays-002`, `arrival-time-001` and `battery-002` (commit f681c91), 2026-12-26
* **Plan:** [hundred-relays](../plans/hundred-relays.md)
* **Follows:** [relay-chain-007](relay-chain-007.md)
* **Continues in:** [statuses-001](statuses-001.md). The statuses are shorter now, and the figures of alarms and statuses changed
* **Kind of numbers:** simulated, LoRa at 2.4 GHz, 30 rock tunnels, 100 for the placement. Battery life is calculated. The rock model has never been measured in a tunnel this narrow.

## Result

* **100 relays meet the requirements for alarms,** also with 10 people, 3 alarms and one relay lost: 99 % arrive within 8.8 s, against 10 s of PER-01. With 75 relays and shorter messages it was 6.4 s.
* **They do not with links 10 dB weaker** than when the relays were placed: 11.1 s. With 75 relays it was 8.9 s.
* **The route gets longer:** 10 km in 90 % of the tunnels with 10 cm of roughness, instead of 7.7 km.
* **Statuses are at the limit.** With 100 relays and 10 people each status comes every 29 s, against 30 s of PER-05. One lost status breaks the limit.
* **A device can measure the time to the entrance,** with 2 B more in each message. The time shown covered the next alarm in 99.1 % to 99.96 % of the cases.
* **A gap in the messages was found and closed.** Some people beyond a lost relay would not have seen that their alarm had been received.

## Alarms

Clocks of ±40 ppm between two nodes, 15 µs of timestamp error, one relay lost. All 100 relays are used in 4 tunnels of 30 with 10 cm of roughness, and in 19 of 30 with 15 cm.

| Scenario | Median / 99 % / slowest | Within 30 s | Longest round |
|---|---|---|---|
| 10 cm, 4 people, 1 alarm | 3.9 / 8.1 / 10.0 s | 100 % | 5.4 s |
| 10 cm, 10 people, 3 alarms | 4.2 / 8.8 / 14.8 s | 100 % | 5.7 s |
| The same, links 10 dB worse | 4.3 / 11.1 / 37.9 s | 99.98 % | 5.7 s |
| 15 cm, 10 people, 3 alarms | 5.7 / 9.2 s / 6 alarms of 8994 never arrived, all in one tunnel | 99.93 % | 5.8 s |

No messages overlapped among 25 million.

## Statuses

Share that reaches the entrance in the round it is due. Average / worst tunnel / tunnels under 99 %, out of 30.

| One relay lost | 100 relays | 75 relays, relay-chain-016 |
|---|---|---|
| 10 cm, 4 people | 99.4 % / 95.7 % / 5 | 99.2 % / 90.0 % / 6 |
| 10 cm, 10 people | 99.3 % / 96.8 % / 5 | 99.1 % / 96.6 % / 8 |
| 15 cm, 10 people | 98.8 % / 90.0 % / 11 | Not run |

With 10 cm they arrive a little more often than with 75 relays, because fewer tunnels run out of relays. But each round is longer, so a lost status costs more time.

A lost relay is noticed after 3 rounds: 23 s at most. In 3 % to 6 % of the cases it is reported as *to check* and not as *offline*, because people were near it.

## Route

100 tunnels each, one relay can be lost everywhere.

| Roughness | Relays for 10 km: median / 90 % | Tunnels where 100 are enough | Route with 100 relays in 90 % of the tunnels | With 75 relays |
|---|---|---|---|---|
| 7.5 cm | 46 / 67 | 100 % | 10 km | 10 km |
| 10 cm | 64 / 100 | 90 % | 10 km | 7.7 km |
| 12.5 cm | 90 / 144 | 66 % | 7.1 km | 5.3 km |
| 15 cm | 118 / 206 | 38 % | 4.9 km | 3.7 km |

## The time to the entrance

* **The turns say when.** The entrance hears a person in the round in which they speak, or not at all. When it does, the moment differs from the one worked out from the map by 0.09 s at most. So one bit for each person, *heard in the round before*, is enough. Sending back the exact turn would cost 12 B and add nothing.
* **What the device shows** is the longest time of the last minute, counted from its turn before the message.

| Scenario, one relay lost | Alarm, from the button: median / 99 % | Shown: median / 99 % | Alarm not later than shown |
|---|---|---|---|
| 10 cm, 4 people | 3.8 / 8.2 s | 6.1 / 14 s | 99.96 % |
| 10 cm, 10 people | 4.2 / 8.9 s | 6.8 / 21 s | 99.95 % |
| 10 cm, 10 people, links 10 dB worse | 4.2 / 24 s | 8.6 / 116 s | 99.1 % |
| 15 cm, 10 people | 5.7 / 10.9 s | 8.9 / 54 s | 99.7 % |

This table includes people who have no path, so its alarms are slower than those above.

* **Why it shows more than the median alarm takes:** it must also cover a button pressed just after the person's turn.

## The gap in the messages

Beyond a lost relay the news of the entrance can arrive through a person, whose message goes back. In the earlier layout the alarms received and the changes of the map were only in the messages out. `chain.py` and `node.py` had them in all messages, so the simulations did not show the problem.

With 10 people and one relay lost, the median time shown would be 8.9 s instead of 6.8 s, and at the 99th percentile over 2 minutes instead of 21 s: those people get no answers at all. Now these fields are in every message, 9 B more in those that go back. Only the list of the relays not online stays in the messages out.

## Battery

Calculated, always listening, new cell at 20 °C / old cell in the cold.

| | Life | Before |
|---|---|---|
| Ordinary relay, 100 or 75 relays | 238 / 133 h | 238 / 133 h |
| Worst relay: 5 relays, 10 people attached | 170 / 95 h | 171 / 96 h |
| Worn device, worst case | 73 / 41 h | 73 / 41 h |

## Limits

* The time shown was not simulated with real clocks. Their error is about 1 ms.
* ns-3 and OMNeT++ were not run again. The rules for the turns have not changed, only the number and length of the messages.
* Collecting and junctions were not run again with 100 relays.

## Repeat

```
python3 simulation/run_chain.py simulation/hundred_relays.json OUTPUT_DIR --steps clocks,presence
python3 simulation/run.py simulation/hundred_relays_placement.json OUTPUT_DIR --steps placement
python3 simulation/arrival_time.py simulation/arrival_time.json OUTPUT_DIR
python3 simulation/battery.py simulation/battery_hundred.json OUTPUT_DIR
```

They take 8 minutes, 1 minute, 3 minutes and 1 second on 4 cores.

| File | Size | SHA-256 |
|---|---|---|
| `data/hundred-relays-001/clocks.json` | 1075045 B | `892fd8e8d8991ec1173499ced213c22f9601867aaafcf4115ed596ac564f3a41` |
| `data/hundred-relays-001/presence.json` | 717676 B | `b868b2f25c4cb550a124fe8258d30f3d56cd76804719b8835d154a5927b6720c` |
| `data/hundred-relays-002/placement.json` | 89591 B | `142c570f849e3c1772151ad10f2cc126a0255e6c6bce17e1e617526b8877b26a` |
| `data/arrival-time-001/arrival.json` | 42384220 B | `0cf939a8c722f728b53640f5317448cfa53823c8810f80d9c536263352ca2517` |
| `data/battery-002/battery.json` | 9765 B | `c54235e715c5b1b7b6a87b727ebaba340fb7e6b8a0ceb05abc9bf5695694a097` |
