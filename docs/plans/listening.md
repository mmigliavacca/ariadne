# Plan: listening only when needed

## Question

Today every node listens in all the turns. Listening in fewer turns saves battery, see [battery-and-collecting-001](../experiments/battery-and-collecting-001.md). The user keeps it as an option, and asked on 2026-12-26 what it does to the messages. How many are lost or late, and how much longer does a relay last?

## Rules compared

Every node knows the map, so it knows who speaks in each turn, and can turn its receiver off.

| Rule | A node listens |
|---|---|
| All the time | In every turn, as in the protocol today |
| 2, 3 or 4 steps | In the turns of the nodes at most so many steps away in the map |
| All if one is missing | As above, and all the time in the round after one in which it did not hear a node next to it |
| All if missing or people near | As above, and relays within 2 steps of a person, the people and the entrance always listen all the time |

With any rule, a node listens in the free turn, and all the time when it has had no news for 3 rounds. A node that sleeps wakes up 1.5 ms before a turn, and misses the message if its clock is wrong by more than that.

## Runs

`listening-001`: `listening.py simulation/listening.json OUT`. LoRa at 2.4 GHz, up to 100 relays, 30 rock tunnels with 20 trials each, messages of 58 B and 120 B, clocks of 40 ppm. All rules meet the same networks, fading and alarms.

* 8 rounds without faults, then a relay stops, and in the same round people press the button. This is the moment in which the messages heard by chance from farther away matter most. 22 more rounds follow.
* Harder cases: links 10 dB worse, 15 cm of roughness, a map that puts people one relay behind their real place, two relays in a row lost, clocks of 80 ppm.

## Metrics

* Latency of the alarms with a path, and share in 30 s (PER-01).
* Share of people's messages that reach the entrance in their round, before and after the loss (PER-06).
* Working relays reported as silent, and rounds without news.
* Hours with an old cell in the cold, from the turns in which each node really listened, with the powers of [battery-001](../experiments/battery-and-collecting-001.md).

## What settles it

A rule is worth proposing if its 99th percentile of the alarms is within 0.5 s of listening all the time in every case, its share of messages within 0.5 points, and an ordinary relay lasts at least 1.5 times as long.

## Not covered

* A node that enters, moves or is collected. Changes of the map are in every message, and requests in the free turn, so any neighbour is enough to learn them.
* Time and energy to turn the receiver on and off. Neither is in the powers used.
* The controller of a node is assumed to use the same power in both cases.

## Changes during the work

In `listening-001` no rule passes in every case. The closest is 4 steps, which fails only with links 10 dB worse (10.4 s against 9.7 s). Run `listening-002` (`simulation/listening_near.json`) adds the two safer versions of 4 steps, with the same draws.
