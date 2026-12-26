# 0010: ns-3 alone for the next network checks

* **Status:** decided by the user on 2026-12-26
* **Details:** [relay-chain-005](../experiments/relay-chain-005.md)

## Context

The protocol was checked in ns-3 and in OMNeT++. Both agree with each other and with our simulator, so running both again adds little.

## Options

| | Gain | Cost |
|---|---|---|
| Both | Two independent radio models | About 45 minutes for each check, nearly all for OMNeT++, and the rules of a node kept up to date three times |
| **ns-3 alone** | Free also for commercial use, much faster | One independent radio model |
| OMNeT++ alone | None over ns-3 | Free only for noncommercial use. Its LoRa module needs two parts replaced |

## Choice

ns-3. The OMNeT++ code stays in the repository as it was for runs `relay-chain-012` and `relay-chain-013`: at most 87 nodes besides the entrance, and the earlier messages.
