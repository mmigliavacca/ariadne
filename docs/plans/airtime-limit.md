# Plan: airtime of each node at 869.5 MHz

Run `relay-chain-015`. Written on 2026-12-24, after a trial with one tunnel and before the recorded run.

## Question

Martino asked how long the node nearest to the entrance transmits in the worst case, and whether the duty cycle is a problem. The limit at 869.5 MHz is 10 % (RAD-02), and 20 % of it stays reserved (RAD-03), so the target is 8 %. There is no such limit at 2.4 GHz.

In a round, a node with c branches in the map sends 1 + c messages. Rounds follow each other without waiting, so a short round with many people after one node keeps that node busy for a large part of the time. No earlier run checked it.

## Rules compared

| Rule | How it works |
|---|---|
| No wait | As simulated so far |
| 3 s | A round starts at least 3 s after the previous one |
| 8 % airtime | A round starts as soon as it can without any node going over 8 %. Every node works out the wait from the map, so all agree on it |

## Messages

The size of the messages is settled here, because it decides the airtime. The message out stays at 48 B. The message back grows from 93 B to 99 B: the 2 B of alarm bits and the 4 B of the relay report were missing. See [the protocol](mesh-protocol.md#4-messages).

## Steps

1. **Calculation:** share of the time in transmission of the busiest node, with everybody after the entrance or after the first relay, with 0 to 75 relays, 4 or 10 people, and side branches. It needs no simulation, because the turns are fixed.
2. **Simulation:** alarm latency with 0 to 40 relays, 4 people, and 10 people with 3 alarms, with and without a lost relay. Rock with 10 cm of roughness, 30 tunnels, 100 trials each. FSK 869.5 MHz alone, and with LoRa 2.4 GHz.

## What settles it

The rule must keep every node at 8 % or less in every network. Among the rules that do, the one with the shorter alarms wins, if it meets PER-01 and PER-02.

## Simplifications

* Perfect clocks. With the expected ones the latencies were the same, see [relay-chain-003](../experiments/relay-chain-003.md).
* Rare messages are not counted: a relay that joins, a node that asks for a map it missed. RAD-03 leaves room for them.

## Changes during the work

Run `relay-chain-014` had a pause of 1 ms between turns instead of 2 ms, because the configuration file couldn't change it. Its results are not used. Run `relay-chain-015` repeats it with the right pause.
