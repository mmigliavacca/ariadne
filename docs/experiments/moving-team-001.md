# Experiment: a team that walks ahead of the map

* **Plan:** [moving-team](../plans/moving-team.md)
* **Runs:** `moving-team-001` to `moving-team-008`, 2026-12-26, see [the list](#runs)
* **Command:** `python3 simulation/moving_team.py simulation/moving_team.json OUT` (and `simulation/listening.py` for the runs with a full network)
* **Kind of result:** simulated. The rock model agrees with one measured cave, and nothing here was measured

## Result

* **The bad case is rare.** The whole team is ahead of the map for 0.1 % of the time with 10 people and 1.5 % with 4. The 13.9 s of [listening-001](listening-001.md) needs that, a lost relay and three alarms together.
* **One person at a time is often ahead,** 14 % to 28 % of the time, but teammates pass the message on. With the rule of the protocol (6 dB for 3 rounds) 99 % of the alarms arrive within 8.1 s, and all within 16 s.
* **At the far end of a long route the margin is gone:** 10.3 s when the last relay is lost, and 10.9 s when links are 10 dB worse, over the 10 s of PER-01.
* **A new rule fixes it, with no more bytes and no more turns.** People come after *the farther of the two relays they hear best*. At the far end 99 % of the alarms arrive within 9.2 s in every case, and more statuses arrive in their round.

## Rules compared while walking

30 rock tunnels of 10 cm of roughness, 3 places in each, LoRa at 2.4 GHz, up to 100 relays. Each cell: 99 % of the alarms at the far end of the route / messages of people that reach the entrance in their round.

| Case | 6 dB for 3 rounds | 3 dB for 1 round | One relay ahead | People speak first | **Farther of the two** |
|---|---|---|---|---|---|
| Placing, 10 people | 9.6 s / 96.3 % | 10.0 s / 96.1 % | 9.0 s / 99.8 % | 8.9 s / 99.4 % | **8.9 s / 99.5 %** |
| Placing, 4 people | 9.2 s / 97.3 % | 9.8 s / 97.3 % | 8.2 s / 99.7 % | 8.2 s / 99.0 % | **8.3 s / 99.0 %** |
| A relay lost | 9.3 s / 96.1 % | 10.3 s / 96.0 % | 8.9 s / 99.8 % | 9.0 s / 99.4 % | **8.9 s / 99.5 %** |
| The last relay lost | 10.3 s / 82.5 % | 10.8 s / 80.2 % | 9.1 s / 99.6 % | 8.9 s / 99.0 % | **9.2 s / 97.5 %** |
| Links 10 dB worse | 10.9 s / 92.7 % | 11.5 s / 92.0 % | 9.1 s / 99.0 % | 9.0 s / 97.4 % | **9.2 s / 97.4 %** |
| Walking in along relays | 9.1 s / 99.2 % | 9.0 s / 99.1 % | 9.1 s / 99.7 % | 9.0 s / 99.7 % | **9.0 s / 99.5 %** |
| Walking out | 9.0 s / 99.3 % | 9.2 s / 99.0 % | 8.9 s / 99.7 % | 9.1 s / 100 % | **9.0 s / 99.7 %** |
| Walking out, a relay lost | 9.0 s / 99.0 % | 9.1 s / 98.6 % | 8.9 s / 99.5 % | 9.1 s / 100 % | **8.9 s / 99.4 %** |

* **A quicker rule does not help.** It makes 1.5 to 2.5 times as many changes, one at a time, and people wait for each other.
* **The new relay takes the people** (also tried) helps a little, and only at the end of the network.
* **People speak first** is slower for people in the middle of the network: 99 % within 9.8 s instead of 8.0 s over all places when walking in, because their message waits for the relays beyond to come back.
* Every alarm arrives within 30 s with every rule. With the chosen one the longest took 15.3 s.

## The same rules in the full network

People standing, a relay lost at the moment of 3 alarms, 20 trials in each tunnel. Each cell: 99 % of the alarms / messages in their round after the loss / the same in the worst tunnel.

| Case | Nearest relay | One relay ahead | **Farther of the two** |
|---|---|---|---|
| 4 people | 8.5 s / 99.8 % / 97.3 % | 8.5 s / 100 % / 99.0 % | **8.5 s / 99.9 % / 99.0 %** |
| 10 people | 9.0 s / 99.2 % / 95.1 % | 9.0 s / 99.6 % / 92.4 % | **9.0 s / 99.8 % / 97.6 %** |
| Links 10 dB worse | 9.7 s / 95.8 % / 81.2 % | 10.2 s / 95.5 % / 65.3 % | **9.7 s / 96.1 % / 80.5 %** |
| 15 cm of roughness | 9.5 s / 99.3 % / 90.5 % | 9.5 s / 99.4 % / 91.6 % | **9.5 s / 99.6 % / 91.7 %** |
| Two relays in a row lost | 11.1 s / 97.0 % / 82.0 % | 11.1 s / 98.2 % / 87.9 % | **11.1 s / 98.4 % / 89.8 %** |

**Why not one relay ahead for everybody.** It is the best while walking, but worse in a few tunnels. When bodies block the link between two relays, the person between them is the bridge, and must speak *after* the farther relay. Put one relay ahead, they speak too early.

## The rule

1. A person who hears two relays well (10 dB of margin) comes after the farther one.
2. A person who hears one well comes after that one.
3. A person who hears none well goes with the farthest relay of the others, so that the others speak later and pass the message on.
4. The entrance moves them when this has pointed to another relay for 3 rounds.

It uses only the report that people already send in every message: the two relays heard best, and whether each is heard well. The first version did not have point 3 (runs 003 and 004): somebody ahead of the last relay, whom only teammates hear, was never moved, and fewer messages arrived in their round than today (92.1 % with 10 people).

**At a junction** the rule applies when one relay comes after the other. If they are on different branches, the one heard best counts. This is a guess, not simulated.

## Two errors found on the way

* **Turns after a map was received.** The code took the branches of a relay in the order in which they were added, but a map sent in a message gives them by number, as the specification says. When a relay entered with people around, the new relay and the others would have had different turns. Fixed in `turns.py`, with a test. The nodes of the earlier network simulations all had the same map, so nobody spoke over anybody there. Only the order of people around one relay changes: with the same cases, the 99th percentile moves by 0.14 s at most (`moving-team-008` against `listening-001`).
* **A person with a path who never speaks.** One alarm of 1800 at 15 cm never arrived, with the rule of today too. The person hears the entrance only through a teammate who speaks after them, so in each of their turns the news is exactly 3 rounds old, and a node with news that old must be silent. In a trial of this case alone, with news good for 4 rounds they were heard in every round (72 of 72, against 0 of 72). This trial is not a recorded run. It was studied next, and news is now good for 4 rounds: see [news-age-001](news-age-001.md). The times on this page are with 3 rounds. With 4 they are up to 0.8 s longer.

## Limits

* Every node learns a change in time, and any message carries what its sender knows of every person. With more than three alarms at once this is optimistic.
* Requests of new relays arrive at the first attempt. No junctions, and no relay placed between two others.
* In a line of people the first has the lowest number, so they speak from the first to the last. Other orders were not tried while walking.
* How much a body blocks the signal is an assumption (7.5 dB for each person).

## Runs

| Run | Commit | What |
|---|---|---|
| `moving-team-001` | 1c350e8 | The first six rules, walking |
| `moving-team-002` | 62f9a2c | One relay ahead, full network |
| `moving-team-003`, `004` | e861c55 | Farther of the two, without point 3. Rejected |
| `moving-team-005`, `006` | 5fe79bf | The rule with point 3, moving back only for 6 dB. 006 is the full network |
| `moving-team-007` | 3921645 | The final rule, from the report alone, for 3 rounds and for 1 round |
| `moving-team-008` | 7148573 | Nearest relay, full network, with the corrected turns |

In the runs with a full network people do not walk, so 006 is valid for the final rule too: it differs only in when people are moved. Runs 003 to 006 used configuration files with the same names as today, at the commits above.

## Data

| File | Size, B | SHA-256 |
|---|---|---|
| `data/moving-team-001/moving_team.json` | 102521047 | `a0823b77218aa0b556d6ffb9b980c667a4f4ae0c613bc13cd3442366aae4fcf2` |
| `data/moving-team-001/summary.txt` | 9522 | `0acac377f63a0a6249c3f4ae43eabe61fac72c1af48c9ed38cdf5e1731b26185` |
| `data/moving-team-002/listening.json` | 11959298 | `1d7cf5d875545abd1af4264b2c3feeea2b6c0b7ca6a7312b5c881559f01eb3a0` |
| `data/moving-team-002/log.txt` | 1533 | `00c90cd7feb1fb06e45cc62843cc53ec9320c68485cbe1a9e61ba8bd165f76f6` |
| `data/moving-team-003/moving_team.json` | 17128318 | `b472c31b7ca61323f3015d611577b5c2eae80f1d79dad3ea53e33596fb49069e` |
| `data/moving-team-003/summary.txt` | 2000 | `17023d85b5ec3b824a85a3d44b430e4b8f52d71740fd0a556a11a290fadd6dab` |
| `data/moving-team-004/listening.json` | 11960003 | `cbffe028eb5de87765c5c7f01e77a0514d96465d43a9d5a89b92e18b36261cf0` |
| `data/moving-team-004/log.txt` | 1532 | `0769f0cc239d3e5d54d3533fcf202aa2778f3b21ffd72e55a86b30d4bcab348a` |
| `data/moving-team-005/moving_team.json` | 17173631 | `128e2e25a8a5c0c5de197f652d043589c36b51e90b883e564442b403a2687d38` |
| `data/moving-team-005/summary.txt` | 1998 | `7a0a2c5c160a8b8d0fdabf39e4dbc299ec5e88fb58ff8a34bf851c9780db2d9f` |
| `data/moving-team-006/listening.json` | 12038221 | `b5c9b5f92578b47a3e2d88fc8b61eaf427f42a7c6e7efdf2c8f1ff63b1ff9a62` |
| `data/moving-team-006/log.txt` | 1533 | `dba25be0e9359cc3f40189d55a474fd0b9bfdac966e123e378d814346a05e554` |
| `data/moving-team-007/moving_team.json` | 34338394 | `e259a21de9d056cacd6684809aef96040b78c62ec9e0ea184db3229f43a5578e` |
| `data/moving-team-007/summary.txt` | 3504 | `c35e8cfb7f373902388986c5a58125eb3fcc2322d848fe583d8b5b6c720cdbef` |
| `data/moving-team-008/listening.json` | 11958950 | `6a672233b04bacc313cde38f4b93e792b87a2aef54722a60828a3f166d7b54e8` |
| `data/moving-team-008/log.txt` | 1533 | `96cda9b558b3db8aef29677eb39c464a82136e36104fb987d728b7777d93c2d4` |

Files are in the project's shared files.
