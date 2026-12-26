# Experiment: listening only when needed

* **Runs:** `listening-001` (commit 59807b9) and `listening-002` (commit c146ee8), 2026-12-26
* **Plan:** [listening](../plans/listening.md)
* **Kind of numbers:** alarms and messages simulated, LoRa at 2.4 GHz, 30 rock tunnels, up to 100 relays. Hours calculated from the simulated listening and the datasheets. The rock model has never been measured in a tunnel this narrow.

## Result

* **Listening only to the nodes one or two steps away loses alarms.** This was the option in the protocol so far. With 10 people and a relay that stops during the alarm, 2 % of the alarms do not arrive in 30 s. With two relays in a row lost, 92 % do not.
* **One rule loses nothing.** A relay listens to the nodes up to 4 steps away. It listens all the time if it missed a node next to it in the round before, or if a person is within 2 steps. People and the entrance always listen all the time. The alarms arrive as when everybody listens all the time, in all seven cases.
* **It helps only relays far from the team.** They last 2.3 times as long: 303 h instead of 133 h with an old cell in the cold. Relays near the team and worn devices last as before, 129 h and 41 h.
* **It is not needed.** The shortest life is the same with or without it, and is already over the 24 h of HW-02.

## Alarms

99th percentile of the latency / alarms that did not arrive in 30 s. A relay stops in the round in which people press the button. 10 people and 3 alarms unless stated.

| Case | All the time | 2 steps | 2 steps, safer | 3 steps | 4 steps | **4 steps, safer** |
|---|---|---|---|---|---|---|
| 4 people | 8.5 s / 0 | 8.6 s / 0.2 % | 8.6 s / 0 | 8.5 s / 0 | 8.5 s / 0 | 8.5 s / 0 |
| 10 people | 9.0 s / 0 | never / 2.0 % | 9.3 s / 0 | 9.3 s / 0.2 % | 9.0 s / 0 | 9.0 s / 0 |
| Links 10 dB worse | 9.7 s / 0 | never / 9.2 % | 10.8 s / 0.4 % | 14.2 s / 0.7 % | 10.4 s / 0.1 % | 9.7 s / 0 |
| 15 cm of roughness | 9.6 s / 0 | never / 1.5 % | 9.6 s / 0 | 9.8 s / 0.3 % | 9.6 s / 0 | 9.6 s / 0 |
| Map one relay behind | 13.9 s / 0 | never / 3.6 % | 13.9 s / 0 | 14.2 s / 0.3 % | 13.9 s / 0 | 13.9 s / 0 |
| Two relays in a row lost | 11.1 s / 0 | never / 92 % | 15.6 s / 0.5 % | never / 1.2 % | 11.1 s / 0 | 11.1 s / 0 |
| Clocks of 80 ppm | 9.0 s / 0 | never / 2.0 % | 9.3 s / 0 | 9.3 s / 0.2 % | 9.1 s / 0 | 9.0 s / 0 |

*Safer:* all the time if a node next to it is missing, or if people are near. The log also has 2, 3 and 4 steps with the first of the two conditions alone: with 4 steps it is not enough when links are 10 dB worse. "Never" means that more than 1 % did not arrive within the time followed. Between 590 and 1800 alarms for each case.

**Why two steps are not enough.** The placement rule guarantees links two relays away, so one lost relay can be crossed. But that leaves one link only, and with 10 people somebody often blocks it. Then the message that arrives comes from farther away, and a node that sleeps does not hear it.

## Messages of the people

Share that reaches the entrance in its round, after a relay is lost.

| Case | All the time | 2 steps | 4 steps, safer |
|---|---|---|---|
| 10 people | 98.97 % | 95.04 % | 98.97 % |
| Links 10 dB worse | 95.14 % | 81.31 % | 95.11 % |
| Clocks of 80 ppm | 98.92 % | 94.62 % | 98.83 % |

With clocks of 80 ppm the difference of 0.1 points comes from nodes that wake at the wrong moment.

## Battery

Hours with an old cell in the cold, 10 people, before the loss.

| Rule | Ordinary relay (median) | Worst 1 % of relays | Worst 1 % of worn devices |
|---|---|---|---|
| All the time | 133 | 128 | 41 |
| 2 steps | 326 | 249 | 47 |
| 4 steps | 303 | 223 | 47 |
| **4 steps, safer** | 303 | 129 | 41 |

With a new cell at 20 °C the ordinary relay goes from 238 h to 541 h. A team that walks is near each relay only for a while, so over a mission most relays are in the first column.

Not counted: the time and the energy to turn the receiver on and off.

## Another thing found: a late map slows alarms

This does not depend on listening. If the map puts the whole team one relay closer to the entrance than it is, 99 % of the alarms take 13.9 s, over the 10 s of PER-01, and only 79 % of the statuses arrive in their round. The relay that hears a person best has already spoken when they do, so the message waits a round. All alarms still arrive in 30 s.

It can happen while the team walks away from the entrance, until the map is updated. How often was measured later, and a new rule avoids it: see [moving-team-001](moving-team-001.md).

## Not covered

A node that enters, moves or is collected while others sleep, junctions, and the part beyond a cut.

## Data

| File | Size, B | SHA-256 |
|---|---|---|
| `data/listening-001/listening.json` | 116879752 | `5c606a8b230b8865aac360d03fd730f9744ae52bff7c4ed606906e45ef87383f` |
| `data/listening-001/log.txt` | 10332 | `e86dcc3d714c19b1d2ad679a73eb9394f982f7ee17b9eefa00f25417bc20e360` |
| `data/listening-002/listening.json` | 33501830 | `55167a5d8dd91458dd2525759df32414aa101214cddfd482d7305fdf7d7df8a0` |
| `data/listening-002/log.txt` | 3297 | `744329ed86157912a43f8bb91ef1d14af67d568f7ec641dc55504a6cd5324ce0` |

Files are in the project's shared files.
