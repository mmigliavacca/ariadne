# Plan: the scheduled relay chain with radio losses

Runs `relay-chain-001` (first attempt, alarms only) and `relay-chain-002` (alarms and relays not online). Written on 2026-12-24, before the recorded runs. It follows [decision 0004](../decisions/0004-scheduled-relay-chain.md) and rests on the rock model of `mesh-simulation-004`.

## Questions

1. Does the chain deliver alarms at least as well as synchronous flooding, on the same tunnels and with one relay lost?
2. Does it meet PER-01 (10 s at the 99th percentile) and PER-02 (99.9 % in 30 s) with 75 relays and with 10 people?
3. How many silent rounds are needed before a relay is declared not online, so that false reports are rare and a real loss is known quickly?
4. Which radios are fast enough?

## Scenarios

The same placed relays, corners, fading draws, bodies, teams and alarms as the flooding runs, on 30 tunnels with 100 trials each. Rock with 10 cm of roughness, 1.5 m × 2.0 m, relays 0.3 m from the wall, at most 75 relays.

| Scenario | Why |
|---|---|
| 4 people, one relay lost | Normal team, PER-10 |
| 10 people, 3 alarms, one relay lost | Largest load, PER-12. Flooding fails here |
| Links 10 dB worse after placement, one relay lost | Mud, water, moved antennas, or a bend not modelled |
| Two consecutive relays lost | The network is cut. Nothing beyond can reach the base, so only what the base reports is checked |
| Concrete, one relay lost | Easier walls |

Flooding is run again from the same code and seeds, so the two are compared on the same commit.

## Rules simulated

* Turns as in `simulation/turns.py`. Each person is a branch of the relay they hear best, chosen before the relay is lost.
* First transmission of a node in a round: 48 B. Later ones: 93 B, with 11 B of presence bits, 2 B of confirmations and room for two statuses or the alarms.
* A node transmits in its turn if news from the base of this round or of the previous one (of the previous two, from run 002) has reached it, even through others. Otherwise it stays silent.
* Relays remember an alarm until the base confirms it, and send it again in every round.
* An alarm confirmation leaves the base in the next round.

## Differences from flooding that can't be avoided

* Rounds and floods have different lengths, so repeats happen at different times.
* Short-term fading is drawn once per flood in flooding. In the chain it is drawn once per round for links between relays, and at every turn for links with a person, because a round lasts seconds and people walk.

## Metrics

Alarm delivery ratio while a path exists, latency, and delivery to the team, as in [metrics](../metrics.md). Added there: false offline reports, and time to report a lost relay.

## What settles it

* The chain stays the base if it meets PER-01 and PER-02 where flooding does, and in the 10-people scenario as well.
* The number of silent rounds is the smallest one with at most 0.1 false reports per 8 h mission (as PER-08) and a real loss reported within 30 s.

## Not covered

Bends of less than 90° (measurements show that a 45° bend can cost up to 20 dB), junctions with radio losses, interference from other networks, clock errors, and people walking past relays far from the team.

## Changes during the work

Run `relay-chain-001` lost up to 0.9 % of the alarms with 10 people, against 0.03 % at most with flooding. With a relay lost and several people between two relays, the only path can pass through a person whose turn comes after that of the next node. News from the base then arrives one round old for each such step, and with the rule of two rounds the node beyond stayed silent for good.

From run `relay-chain-002` a node may send with news of the last three rounds. Announcing a change in two rounds is still enough. A trial of the 10-people scenario gave the same result with 3, 4 and 6 rounds, so 3 is used.

Run `relay-chain-002` measured false offline reports only while another relay is really lost. Run `relay-chain-003` (`simulation/relay_chain_healthy.json`) adds the normal case, with every relay working. Written before that run.
