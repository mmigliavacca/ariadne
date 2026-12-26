# Plan: 100 relays, and the measured time to the entrance

The user asked for both on 2026-12-26: at most 100 relays instead of 75, with 12 people, and on each device the measured time its messages take to reach the entrance. Radio: LoRa at 2.4 GHz alone.

## Questions

1. What do 100 relays cost in the length of a round, alarms and statuses, and how far do they reach?
2. How can a device measure the time to the entrance, and does the value shown hold for the next alarm?

## A gap found while planning

`node.py` and `chain.py` assumed that every message carries what the entrance says: alarms received, and changes of the map. In the byte layout only the messages *out* had room for it. Beyond a lost relay the news can arrive only through a person, whose message goes *back*. So some people would never have seen that their alarm had been received.

## What changes

| | 75 relays | 100 relays |
|---|---|---|
| One bit for each device | 88 bits, 11 B | 113 bits, 15 B |
| Out | 48 B | 58 B: 8 B for the bits, 2 B for the answers |
| Back | 99 B | 112 B: 4 B for the bits, 9 B for what the entrance says |
| Map, in the free turn | 99 B | 120 B. The free turn gets longer than the others |

**The answers** are one bit for each person: *heard in the round before*. The device knows when it sent the message, on its own clock. The turns give the moment within the round in which the entrance hears it. If the bit is off, the message counts as arrived when a later one does.

**What the device shows:** the longest time of the last minute, counted from its previous turn, so that it covers a button pressed at any moment. Without answers for more than two rounds the time shown grows.

## Runs

| Run | Command | Scenarios |
|---|---|---|
| `hundred-relays-001` | `run_chain.py simulation/hundred_relays.json OUT --steps clocks,presence` | Those of `relay-chain-016`, and rock with 15 cm of roughness, where all 100 relays are used |
| `hundred-relays-002` | `run.py simulation/hundred_relays_placement.json OUT --steps placement` | Rock with 7.5 cm to 15 cm of roughness |
| `arrival-time-001` | `arrival_time.py simulation/arrival_time.json OUT` | 4 and 10 people, one relay lost, links 10 dB worse. Answers in every message, and only in the messages out |
| `battery-002` | `battery.py simulation/battery_hundred.json OUT` | 5 to 100 relays |

30 tunnels each, 100 for the placement.

## What settles the questions

* PER-01 and PER-02 must hold with 100 relays: 99 % of the alarms within 10 s, 99.9 % within 30 s.
* PER-05 and PER-06, the statuses, are reported even if they fail.
* The time shown must be at least the real time of the alarm in 99 % of the cases or more, and close to it when the network works.
