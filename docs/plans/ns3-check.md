# Plan: check the scheduled relay chain in ns-3

Run `relay-chain-007`. Written on 2026-12-24, before the recorded run. It follows [decision 0004](../decisions/0004-scheduled-relay-chain.md) and the results in [relay-chain-001](../experiments/relay-chain-001.md) to [003](../experiments/relay-chain-003.md).

## Why ns-3 and not OMNeT++

_Later the same day Martino stated that Ariadne is not a commercial project today. OMNeT++ is now used too: see the [OMNeT++ check](omnetpp-check.md)._

OMNeT++ was the first choice. Its [license](https://github.com/omnetpp/omnetpp/blob/omnetpp-6.1.0/doc/License) is free only for noncommercial use, and names the "design of commercial hardware or software networking products" among the commercial ones. We took Ariadne as a commercial product, so OMNeT++ would need a paid license (OMNEST). FLoRa is LGPL-3.0, but needs OMNeT++.

ns-3 is GPL-2.0-only, also for commercial use, and so is its LoRa module. Nothing was built or run with OMNeT++.

## Question

Does an independent, event-driven implementation of the protocol give the same results as `simulation/chain.py`?

`chain.py` advances the whole network one turn at a time, and knows the state of every node. In ns-3 each node is a separate program with its own clock. It knows only the map and the bytes it received, and decides alone when to send and when to listen.

## What is shared, and what is not

| Part | Source |
|---|---|
| Tunnels, relays, losses of every link, people, lost relay, time of the alarm | Exported from our simulator, so it is **not** checked here |
| Short-term fading and share of messages lost near the sensitivity | Same formulas, other random draws |
| Turns, airtime, clocks, messages in bytes, listening, overlaps, half-duplex radio | Written again in C++, or taken from ns-3 and its LoRa module |

## Steps

1. **Exact check.** No fading, perfect clocks, and every link either works or does not. Nothing is random, so each alarm must arrive in the same turn in both simulators.
2. **Alarms.** With fading and clocks of ±40 ppm, a pause of 2 ms: 4 people, and 10 people with 3 alarms, one relay lost, rock with 10 cm of roughness, LoRa 2.4 GHz. 30 tunnels with 20 trials each, the same in both.
3. **Reports.** Relays reported as silent for 3 rounds, with links 10 dB worse, where false reports are frequent enough to compare: 30 tunnels, 3 trials, 100 rounds.

## What settles it

* Step 1: the same turn for every alarm. Any difference is explained, and fixed on the wrong side.
* Step 2: the medians within 0.2 s, the 99th percentiles within 1 s, and the same alarms delivered in 30 s, apart from single cases.
* Step 3: the counts of false reports within the spread expected from chance (two standard deviations of a Poisson count).
* The messages fit in 48 B and 93 B when written as real bytes.

## Not covered

A wrong model of the tunnel would give the same wrong result in both. Only measurements can check that.

## Changes during the work

A trial with 4 tunnels showed that `chain.py` accepted an alarm raised while its sender was already transmitting, and put it in that same message. In ns-3 it waits for the next round, as it must. `chain.py` is corrected before the recorded run. The alarms of runs 002, 005 and 006 were a little optimistic: run `relay-chain-008` repeats the alarms of run 002 with the correction (`simulation/relay_chain_fixed.json`).

In the recorded run no messages overlapped in ns-3. Run `relay-chain-009` (`simulation/relay_chain_ns3_control.json`) is a control, to show that ns-3 does see overlaps when the clocks are bad: 400 ppm, ten times the expected error. Alarms must be lost in it.

The control showed more lost alarms in ns-3 than in `chain.py`. A node of ns-3 listens only from 1.5 ms before to 1.5 ms after the expected start, so with bad clocks it also misses messages that don't overlap. `chain.py` ignores this. Run `relay-chain-010` (`simulation/relay_chain_ns3_stress.json`) repeats in ns-3 the stress case of run 006, which `chain.py` had found acceptable, and adds the expected clocks with links 10 dB worse.

In run 010 the stress case fails PER-01 in ns-3. A crystal of ±20 ppm can be 59 ppm slow at 0 °C, with the worst values of its datasheet, so the limit between 40 ppm and 100 ppm matters. Run `relay-chain-011` (`simulation/relay_chain_ns3_cold.json`) tries 60 ppm and 80 ppm, with the expected timestamp error of 15 µs.

## Again with 100 relays (2026-12-26)

The runs above had at most 75 relays and messages of 48 B and 93 B. Run `hundred-relays-004` (`simulation/hundred_relays_ns3.json`) repeats the three steps with the limits and the messages of today: up to 100 relays, 58 B and 120 B. It adds alarms with links 10 dB worse and with 15 cm of roughness. What settles it stays the same.

Only ns-3 is used, see [decision 0010](../decisions/0010-one-network-simulator.md).
