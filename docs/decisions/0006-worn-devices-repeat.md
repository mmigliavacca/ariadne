# 0006: worn devices repeat the messages of others

* **Status:** decided by the user on 2026-12-26, "if possible without complications"
* **Evidence:** [mesh-protocol](../plans/mesh-protocol.md), [collecting-radio-001](../experiments/collecting-radio-001.md)

## Context

The first person of a team often blocks the signal for those behind. A person beyond the last relay is reached only through the others.

## Options

| | Gain | Cost |
|---|---|---|
| **Worn devices repeat** | Whoever is behind is reached through the others. The last relay can be collected when one person hears the one before | Each device must follow the turns and the map, like a relay |
| Only relays repeat | Simpler worn devices | Everybody must stay in reach of a relay. While collecting, the relay stayed dark in about half of the cases or more |

## Choice

Worn devices repeat. The main path never depends on them.

## Is it without complications?

Yes. Every node already sends one message in its turn, with what it knows of everybody. Data of others travel in that message, so there are **no more messages, no more turns and no more energy**. The worn device must know the map and the turns anyway, to know when to speak. It runs the same program as a relay.
