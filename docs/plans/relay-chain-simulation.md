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

## Addition: a better offline report, and a junction

Written on 2026-12-24, before runs `relay-chain-004` (reports) and `relay-chain-005` (junction).

### Offline or to check

In run 003 the false reports with normal links came from the last relays, hidden by the team. The new rule gives two different messages after three silent rounds:

* **Offline:** a relay one or two steps away is online, measured the silent one at 6 dB or more above sensitivity, and nobody is near that stretch. Near means that the relay closest to a person lies between the two, ends included.
* **To check:** a relay one or two steps away is online, but the link was weak or people are near it.

The network knows both facts: nodes report the signal of their neighbours, and each person's closest relay. In the simulation the measured signal is the mean margin of the link.

**What settles it:** at most 0.1 false *offline* reports per 8 h, also with links 10 dB worse, and every real loss reported as one or the other within 30 s. The share of real losses reported as offline is also given. Thresholds of 3 dB and 10 dB are tried as well. Run 003 is repeated on the same tunnels and seeds.

### Junction

* **Geometry.** A trunk of 3000 m, then the main tunnel goes straight on for 2000 m and a side tunnel leaves at 90° for 2000 m. Links between the side tunnel and the rest take the loss of a corner at the junction, from the same measured sites. The opening itself adds no loss to the straight path, which is an optimistic assumption.
* **Placement.** Same rule: a new relay hears two relays already placed with a margin of 10 dB. Relays of either tunnel count. If no such place exists within 30 m, one relay is added where the person stands, first of all in the crossing itself, and then a second one, as in the straight tunnel.
* **Team.** Half at the end of each branch: 2 and 2 people with one alarm, or 5 and 5 with three alarms.
* **Lost relay.** Any relay at random, or the one closest to the junction.
* **Questions.** How many relays does a junction add, against the same length of straight tunnel? Do alarms still meet PER-01 and PER-02, also when the relay at the junction is lost?
* 30 tunnels, 100 trials each, rock with 10 cm of roughness and concrete, dual band and 2.4 GHz LoRa.

## Addition: clock errors

Written on 2026-12-24, before run `relay-chain-006` (`simulation/relay_chain_clocks.json`).

**Question.** Do ordinary watch crystals keep the turns apart, and how long must the pause between two turns be?

**Rule.** The entrance gives the time. A node sets its clock from each message it hears, if the news of that message is at least as recent as its own. So its time never comes from news older than the news it needs to send, which is of the last three rounds at most.

**Bound without simulation.** Two nodes can drift apart by at most twice the crystal error for three rounds, plus the timestamp errors added at each hop, out and back. With 40 ppm and rounds of 3.7 s the drift is 0.9 ms at most. Setting the clock again on the way back adds timestamp errors, but keeps neighbours close to each other, which is what the turns need.

| Parameter | Value | Origin |
|---|---|---|
| Crystal error | 40 ppm, each clock fast or slow by the whole amount | [CTS TF32](https://www.ctscorp.com/Files/DataSheets/Passives/FCP/Crystals/crystals-TF32-datasheet.pdf): ±20 ppm at 25 °C, -0.034 ppm/°C², ±3 ppm in the first year. At 5 °C that is 37 ppm slow at most, with the typical values |
| Timestamp error at each hop | 15 µs, standard deviation | About 15 µs is cited for one-way LoRa methods with interrupts in [PMC11991044](https://pmc.ncbi.nlm.nih.gov/articles/PMC11991044/). The original papers were not read, and whether it is a standard deviation is not known |
| Propagation delay | 1 µs per hop, not compensated | 300 m |
| Time to switch from receiving to sending | 0.3 ms | Assumed, to be measured on boards. The radio alone needs about 0.1 ms from standby (SX1280 datasheet, rev 2.2) |
| Pause between turns | 1 ms, as in all runs so far, and 2 ms | |
| Stress case | 100 ppm and 50 µs | More than twice the expected errors |

* A gap shorter than the switching time counts as an overlap, and **both messages are lost for every node**. This is pessimistic: a real node would notice that it is still receiving.
* Four rounds without alarms come first, so that the clocks drift. Then the alarms of run 002, with the same tunnels and draws in every clock case.
* Rock with 10 cm of roughness, one relay lost: 4 people, 10 people with 3 alarms, and links 10 dB worse. Dual band and 2.4 GHz LoRa, 30 tunnels, 100 trials each.

**What settles it.** The shortest pause with which PER-01 and PER-02 are still met and overlaps are under 1 in 100 000 messages, in the expected case. The stress case shows how much room is left. The largest offset between a sender and its receivers tells how early a node must start listening.

**Not covered.** Two parts of a cut network that join again, each with its own time.
