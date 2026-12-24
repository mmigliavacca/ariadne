# 0004: A scheduled relay chain as the base of the protocol

* **Status:** decided by the user on 2026-12-24, as the base to simulate
* **Details:** [mesh protocol](../plans/mesh-protocol.md)

## Context

[Mesh simulation 001](../experiments/mesh-simulation-001.md) used synchronous flooding, where relays repeat a message at the same instant. The user asked to define the protocol before any further network analysis.

## Options

| Option | Gain | Cost |
|---|---|---|
| **Scheduled relay chain**, one sender at a time | No overlapping transmissions. The next relay has already heard the message when one is lost | The order of the relays must be kept up to date |
| Synchronous flooding | No order to manage, already simulated | Needs precise timing. No test found with LoRa on chains of 50 relays |
| Routed mesh, like Meshtastic | Existing software | Collisions, and delays that can't be predicted |

## Choice

The scheduled relay chain, with these conditions stated by the user:

* The order is found while the relays are placed. It is never assumed in advance, and adding a relay must take it into account.
* Junctions are uncommon, but should be handled if possible.
* Status messages are grouped on the way back to the entrance.
* The system must recognise a relay that is not online.

## Reasons

Relays already stand in a line and each one hears the two before it (PER-10). The chain uses both facts, and avoids the least proven part of flooding.

## What could change this

* The simulation with radio losses confirms the chain, see [relay-chain-001](../experiments/relay-chain-001.md). Flooding stays faster with 4 people.
* A test on real boards. The closest published test of a similar chain has [7 nodes](https://pmc.ncbi.nlm.nih.gov/articles/PMC7867064/).
