# Experiment: collecting the relays with the radio signal of the tunnel

* **Runs:** `collecting-radio-001` (commit d7b83f9, rules before the correction and two alternatives), `collecting-radio-002` (commit 3aa7212, rule chosen), `collecting-radio-hearing` (commit 6b34a37, how well each person hears) and `collecting-003` (commit 3aa7212, the logic of [battery-and-collecting-001](battery-and-collecting-001.md) again), 2026-12-25
* **Plan:** [collecting-radio](../plans/collecting-radio.md)
* **Kind of numbers:** simulated. The rock model has never been measured in a tunnel this narrow, and the shadow of bodies in a tunnel is assumed: 7.5 dB for each person, with a spread of 4 dB.

## Result

* **Losing 30 % of the messages on every link is not a realistic case.** Relays placed with the rule of the project lose almost nothing. With all links 10 dB worse than when the relays were placed, both copies of a message are lost in 0.01 % of the cases, 1.5 % on the worst stretch.
* **The real problem was another one, and is now corrected.** With the previous rule the last relay stayed dark, with the team next to it, in 48 % to 64 % of the cases with 4 people and in 97 % or more with 10. Everybody had to hear the relay before well, but people block those who walk behind them.
* **New rule:** the relay can be taken when it is the last and the whole team is together. It is carried on, still working, and leaves the network by itself when somebody hears another relay well.
* **With both bands the relay never stayed dark with 4 people,** also with one relay lost, or all links 10 dB worse. On arrival at the next relay the team waits nothing in 84 % of the cases, and 6.6 s at most. All waits are between relays less than 20 m apart, around corners.
* **LoRa at 2.4 GHz alone is weaker here:** the relay stays dark in 1.6 % of the cases with 4 people and 6.5 % with 10. A lower limit and a gathered team bring this to 0.8 % and 0.4 %, see [LoRa alone](#lora-alone).
* **Open: a person 100 m behind the others** has no path to the entrance for 4 % to 10 % of the walk, and the relay doesn't always warn.

## Messages lost between relays

Share of messages lost on the links from one relay to the next, and to the one after. Average / worst link, over all the links of 30 tunnels.

| | Next relay | The one after | Both copies |
|---|---|---|---|
| As placed, Both bands | 0.00 / 0.3 % | 0.00 / 0.3 % | 0.00 / 0.0 % |
| As placed, FSK | 0.00 / 0.5 % | 0.01 / 0.3 % | 0.00 / 0.0 % |
| As placed, LoRa | 0.00 / 0.2 % | 0.00 / 0.5 % | 0.00 / 0.0 % |
| All links 10 dB worse, Both bands | 0.52 / 16.1 % | 2.69 / 14.8 % | 0.01 / 1.1 % |
| All links 10 dB worse, FSK | 0.42 / 13.7 % | 2.87 / 15.7 % | 0.01 / 1.5 % |
| All links 10 dB worse, LoRa | 0.62 / 15.5 % | 2.54 / 14.5 % | 0.01 / 1.2 % |

* A message is lost only when both copies are, because the relay after hears it too.
* **What 30 % on every link means.** It needs a margin of about -1.5 dB everywhere, at least 11 dB less than the smallest margin accepted when placing. Most links to the next relay have much more than the minimum.
* With a person at one end the signal changes much faster. A margin of 10 dB loses 4 % of the messages, and 20 dB loses 0.4 %. The first person usually hears the relay before with more than that.

## Why the previous rule failed

Margin of the relay before the last one, for 4 people in a line next to the last relay, 8 m apart, facing the entrance. Median / lowest tenth, and how often it is heard well (10 dB).

| Person | Both bands | FSK 869.5 MHz | LoRa 2.4 GHz |
|---|---|---|---|
| First | 50 / 12 dB, 92 % | 34 / 14 dB, 96 % | 38 / 9 dB, 89 % |
| Second | 38 / -1 dB, 74 % | 19 / -1 dB, 67 % | 21 / -8 dB, 64 % |
| Third | 28 / -11 dB, 64 % | 8 / -13 dB, 48 % | 13 / -17 dB, 53 % |
| Fourth | 18 / -23 dB, 55 % | -3 / -26 dB, 37 % | 3 / -28 dB, 43 % |
| All four | 54 % | 36 % | 42 % |

| Rule, 4 people unless stated | Dark: both bands / FSK / LoRa |
|---|---|
| Before: everybody hears another relay with 10 dB | 48 % / 64 % / 58 % |
| The same with 3 dB | 40 % / 58 % / 52 % |
| Before, 10 people | 97 % / 97 % / 100 % |
| Everybody close to the relay (30 dB of margin) | 2.5 % / 1.4 % / 12 % |
| **Chosen:** the team linked from person to person, 20 dB | **0 % / 0 % / 1.6 %** |

## The rule chosen

One relay in eight, in 30 tunnels. *Dark*: with the team next to the last relay, it does not say that it can be taken for 60 s. *Known*: time from the button until the relay before knows it is the last, median / 99th percentile. *Wait*: on arrival at the next relay, share with no wait at all, then 99th percentile / maximum.

| Case | Radio | Dark | Known | No wait | Wait |
|---|---|---|---|---|---|
| 4 people | Both bands | 0.0 % | 2.4 / 7.1 s | 84 % | 4.4 s / 6.6 s |
| 4 people | FSK | 0.0 % | 1.8 / 4.7 s | 95 % | 3.2 s / 4.5 s |
| 4 people | LoRa | 1.6 % | 2.3 / 15.6 s | 84 % | 6.6 s / over 60 s |
| 4 people, one relay lost | Both bands | 0.0 % | 2.4 / 6.7 s | 83 % | 4.7 s / 5.7 s |
| 4 people, one relay lost | FSK | 0.0 % | 1.8 / 4.8 s | 95 % | 3.1 s / 4.2 s |
| 4 people, one relay lost | LoRa | 2.4 % | 2.4 / 19.0 s | 84 % | 5.3 s / over 60 s |
| 4 people, links 10 dB worse | Both bands | 0.0 % | 3.0 / 33.4 s | 84 % | 4.4 s / 6.6 s |
| 4 people, links 10 dB worse | FSK | 0.0 % | 2.3 / 17.0 s | 95 % | 3.2 s / 7.0 s |
| 4 people, links 10 dB worse | LoRa | 3.7 % | 3.1 / 36.9 s | 83 % | over 60 s / over 60 s |
| 4 people, facing away | Both bands | 0.0 % | 2.7 / 14.6 s | 84 % | 4.4 s / 6.6 s |
| 4 people, facing away | FSK | 0.0 % | 2.0 / 10.1 s | 95 % | 3.2 s / 4.5 s |
| 4 people, facing away | LoRa | 2.9 % | 2.5 / 26.0 s | 84 % | 6.6 s / over 60 s |
| 10 people | Both bands | 0.0 % | 3.2 / 8.6 s | 82 % | 6.7 s / over 60 s |
| 10 people | FSK | 1.0 % | 2.6 / 6.4 s | 93 % | 5.0 s / over 60 s |
| 10 people | LoRa | 6.5 % | 2.7 / 65.0 s | 80 % | over 60 s / over 60 s |
| 4 people, the last 100 m behind | Both bands | 8.7 % | 2.6 / over 60 s | 80 % | over 60 s / over 60 s |
| 4 people, the last 100 m behind | FSK | 19.3 % | 2.1 / over 60 s | 80 % | over 60 s / over 60 s |
| 4 people, the last 100 m behind | LoRa | 13.1 % | 2.4 / over 60 s | 75 % | over 60 s / over 60 s |

* *Known* mixes networks of 2 to 75 relays. By relays left, 4 people, median / maximum:

| Relays left | Both bands | FSK 869.5 MHz | LoRa 2.4 GHz |
|---|---|---|---|
| 61 to 75 | 5.1 / 10.2 s | 3.2 / 4.8 s | 4.4 / 7.7 s |
| 31 to 60 | 3.1 / 13.4 s | 2.1 / 4.2 s | 2.8 / 8.0 s |
| 11 to 30 | 1.5 / 7.0 s | 1.4 / 6.0 s | 1.5 s / over 60 s once |
| 2 to 10 | 1.0 / 2.0 s | 1.0 / 1.8 s | 0.5 / 1.4 s |

* **Weaker links delay the signal, but not the team.** With links 10 dB worse the relay leaves the network up to 33 s after the button with both bands, because the team first has to walk closer. The next relay still knows in time.
* **The path holds.** With both bands nobody in a group of 4 was without a path for more than 0.01 % of the walk, and 0.4 % with links 10 dB worse. With LoRa alone 0.3 % and 0.8 %, with 10 people 1.4 %.
* **A person 100 m behind** has no path for 3.5 % of the walk with both bands, 9.9 % with FSK and 6.8 % with LoRa. Their alarm waits until they come closer. Asking for 30 dB instead of 20 dB warns more often (15 % to 38 % of the cases instead of 9 % to 19 %), but does not shorten the time without a path, and makes a group of 10 wait more.

## LoRa alone

The user then excluded the dual band ([decision 0005](../decisions/0005-one-band.md)). Runs `collecting-radio-003` (commit 5c93b5c) and `collecting-radio-005` (commit 0652b58) look for a way to close the gap of LoRa at 2.4 GHz alone. Same tunnels and rule.

| Case, LoRa alone | Dark | Blocked on arrival over 60 s | Longest wait on arrival | No path while walking |
|---|---|---|---|---|
| 4 people, strong link is 20 dB (before) | 1.6 % | 0.8 % | Over 60 s | 0.29 % |
| 4 people, 10 dB | 1.6 % | 0.8 % | Over 60 s | 0.29 % |
| **4 people, 10 dB, gathered 2 m apart** | **0.8 %** | **0 %** | **6.6 s** | **0.05 %** |
| 10 people, 20 dB (before) | 6.5 % | 4.5 % | Over 60 s | 1.36 % |
| 10 people, 10 dB | 4.1 % | 3.7 % | Over 60 s | 1.22 % |
| **10 people, 10 dB, gathered** | **0.4 %** | **0 %** | **6.9 s** | **0.18 %** |
| 4 people, links 10 dB worse, 20 dB (before) | 3.7 % | 2.0 % | Over 60 s | 0.78 % |
| The same, 10 dB | 2.0 % | 0.8 % | Over 60 s | 0.78 % |
| **The same, 10 dB, gathered** | **1.2 %** | **0 %** | **6.6 s** | **0.50 %** |

* **A strong link is now 10 dB,** the same limit used to hear a relay well. The relay stays dark less often, and nobody is without a path for longer.
* **Gathering solves nearly all the rest.** If the relay stays dark, the team comes close to it. What is left is 2 cases of 245 with 4 people, and 1 with 10.
* **The lower limit warns less about a person 100 m behind:** 8.6 % of the cases instead of 13.1 %. Their time without a path does not change (6.9 % instead of 6.8 %). That warning needs a rule of its own.
* `collecting-radio-004` (commit d7a7ec1) is void: the distance between people was written where the code does not read it, so it repeats the 8 m cases.

## Limits

* One in eight relays, each in a network in steady state, not a whole retreat. Rare cases under about 0.5 % can't be seen.
* The shadows stay the same while the team stands still. In reality people move, so a dark relay is more likely to light up after a few steps.
* Straight walk at 1 m/s, no junctions. The next relay but one is assumed on.
* Corners are at 90° only. Relays a few metres apart, before and after a corner, are the cases with a wait.

## The random losses again

`collecting-003` repeats the logic of [battery-and-collecting-001](battery-and-collecting-001.md) with one more correction: a request leaves in the next message, not from the next round. With 61 to 75 relays, LoRa and 4 people, median / 99th percentile:

| Messages lost on every link | Before | Now |
|---|---|---|
| None | 6.5 / 8.3 s | 4.5 / 6.8 s |
| 10 % | 6.8 / 11.5 s | 4.8 / 10.0 s |
| 30 % | 21.5 / 112 s | 20.8 / 99.5 s |

## Repeat

```
python3 simulation/collecting_radio.py simulation/collecting_radio.json OUTPUT_DIR
python3 simulation/collecting_radio.py simulation/collecting_radio.json OUTPUT_DIR --hearing
python3 simulation/collecting.py simulation/collecting.json OUTPUT_DIR
python3 simulation/collecting_radio.py simulation/collecting_radio_lora.json OUTPUT_DIR
python3 simulation/collecting_radio.py simulation/collecting_radio_gathered.json OUTPUT_DIR
```

They take 20 minutes, 30 seconds, 4 minutes, 5 minutes and 2 minutes on 4 cores. The record inside `collecting-radio-hearing` carries the ID `collecting-radio-002`, because it uses the same configuration. Raw data are in the shared files:

| File | Size | SHA-256 |
|---|---|---|
| `data/collecting-radio-001/collecting_radio.json` | 2297189 B | `7edc7b9542d8464f26b5945bb1d45c8bed72fe8d1173b86e4bfb230b90466245` |
| `data/collecting-radio-002/collecting_radio.json` | 3957613 B | `9a314b836a09bf1e46e89cd68034fe428813bbb3846973dd4f9d5949d930bce2` |
| `data/collecting-radio-003/collecting_radio.json` | 951440 B | `c4870d2b39c04f024001909f8bd248d7c0368b29e3452b1bcc7b2e4a813f2561` |
| `data/collecting-radio-004/collecting_radio.json` | 475334 B | `c166f3772ab9a6eb8a55d611a0a7fb19d1025ac24b44009c7bbf54da8f1d25cf` |
| `data/collecting-radio-005/collecting_radio.json` | 475496 B | `bc9a74f91f19c6416a96e4911d2177559cf6d80c75fc4dd32ee2d9f7ec2aee00` |
| `data/collecting-radio-hearing/hearing.json` | 237927 B | `f2fa7fe9070fa855091334a6ccdd605f1e6923d7c92abe49e2f65cc44ab60663` |
| `data/collecting-003/collecting.json` | 4006551 B | `d1f05feb2138154d1f7d4e69da0e514f032fca078ec3a23bfb65282b57a36703` |
