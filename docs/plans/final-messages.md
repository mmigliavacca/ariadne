# Plan: the scheduled relay chain with its final messages

Runs `relay-chain-016` and `relay-chain-017`. Written on 2026-12-24, before the runs.

## Why

Writing the messages byte by byte in [`simulation/messages.py`](../../simulation/messages.py) changed two things from the earlier runs:

* **Size.** A message back takes 99 B. Runs 001 to 013 used 93 B. Run 015 already used 99 B.
* **Which message.** Only a node with somebody after it sends a message out. The last relay of a branch now sends 99 B instead of 48 B, because it also has a report to give. A person with others after them sends 48 B first, instead of 99 B.

The numbers in the protocol document must come from the protocol it describes.

## Questions

1. Do the alarms still meet PER-01 and PER-02?
2. Do the airtime results of [relay-chain-006](../experiments/relay-chain-006.md) still hold?
3. Does a status arrive often enough with 10 people (PER-05, PER-06)? A status has one round to travel, so it arrives when the presence bit of its owner arrives in that round.
4. Do ns-3 and OMNeT++ still agree with `chain.py`?

## Runs

| Run | Configuration | What |
|---|---|---|
| 016 | `simulation/relay_chain_final.json`, steps `clocks,presence,airtime` | 30 rock tunnels with 10 cm of roughness, 100 trials each. Dual band, FSK 869.5 MHz and LoRa 2.4 GHz. Clocks of ±40 ppm for the alarms, pause of 2 ms |
| 017 | `simulation/relay_chain_final_check.json` | The check of [ns3-check](ns3-check.md) and [omnetpp-check](omnetpp-check.md) with the final messages |

## What settles it

* Alarms: 99th percentile of 10 s or less, and 99.9 % within 30 s.
* Status: 99 % or more of the statuses arrive in their own round. If less, the document says so and lists the options.
* Check: the limits of the earlier plans.

_After run 017, run `relay-chain-018` repeated the exact check with `simulation/relay_chain_final_exact.json`, to confirm a correction in `chain.py`. See [relay-chain-007](../experiments/relay-chain-007.md)._
