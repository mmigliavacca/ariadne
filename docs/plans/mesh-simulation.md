# Plan: simulation of the mesh

Run `mesh-simulation-001`. Written before the simulation code. Later changes are listed at the end.

## Questions

1. How many relays does a 10 000 m route need, with and without surviving the loss of any one relay (PER-10)? Is the limit of 50 (HW-04) enough?
2. What do corners do to each band?
3. What do people in a tunnel 1.5 m wide do to the links?
4. Do the 40 m to 100 m measured between relays by cave rescue teams contradict the 200 m that 50 relays need?
5. Do alarms meet PER-01 and PER-02 over the resulting chain, also after a relay is lost?

## Candidates

From [decision 0001](../decisions/0001-technologies-to-simulate.md), with the radio values of `analysis/technology_screening.json`:

| Candidate | Settings simulated |
|---|---|
| A. Dual band | 869.5 MHz (LoRa SF7, then FSK) with 2.4 GHz LoRa |
| B. 869.5 MHz alone | LoRa SF7, FSK 50 kbit/s |
| C. DECT NR+ | 1.9 GHz |
| D. 2.4 GHz alone | LoRa SF7 812 kHz, 802.15.4 |

## Steps, from simple to detailed

1. **Straight tunnel.** Sum of the waveguide modes of a rectangular tunnel with lossy walls, for any antenna position. Check: a separate calculation with image rays, free space, and the slopes measured in the concrete tunnel [1].
2. **Rock.** Two correction terms, fitted to the mines of [1] at 915 MHz and 2450 MHz. The error is measured by leaving out one mine at a time, and it is carried into the simulation as a random difference between tunnels.
3. **People.** Each body is an absorbing screen that cuts a hole in the field, which is then split into modes again. Check: indoor measurement at 2.4 GHz.
4. **Corners.** Measured losses only [13], with their dependence on the distance between radio and corner. One of the measured sites is drawn at random for each corner.
5. **Placing the relays.** Simulated team walks along a random route and places each relay as far as the measured signal allows. The number of relays is a result, not an input.
6. **Network.** Alarms travel by synchronous flooding, slot by slot, over the relays placed in step 5, with fading, people in the way, simultaneous alarms, status traffic and lost relays.

## Scenarios

| Parameter | Reference | Variations |
|---|---|---|
| Tunnel | Rock, 1.5 m × 2.0 m | Concrete 1.5 m × 2.0 m. Rock 3.0 m × 2.55 m and 6 m × 5 m |
| 90° corners | 1 for each km | None, 5 for each km |
| Relay position | On the wall, 1.5 m high, 0.1 m from the surface | On the floor, 0.1 m high. Centre of the tunnel, as an ideal case |
| Placing rule | Each relay hears the two before it, 10 dB above sensitivity | Hears only the one before. Margin 6 dB and 15 dB |
| Team | 4 people in one group within 30 m | 10 people in two groups 500 m apart |
| Relays lost | None | One random relay |
| 2.4 GHz power | 10 dBm | 20 dBm, if the rules allow it |

Tunnels, corners, fading and alarm times come from the same seeds for every candidate.

## Metrics

As defined in [metrics](../metrics.md), and two more:

* **Relays needed:** relays placed to cover the route. Median, and value not exceeded in 90 % of the tunnels.
* **Reach with 50 relays:** distance from the entrance to the last point covered when relays run out.

At least 3000 alarms for each network scenario.

## What settles it

* A candidate **fits** a scenario if 90 % of the simulated tunnels need 50 relays or fewer, with PER-10 met.
* A candidate passes the network step if it delivers 99.9 % of alarms within 30 s, with the 99th percentile at 10 s or less.
* The candidate for the hardware is the one that fits most scenarios, judged on its worst scenario first. If none fits the reference scenario, the report says which requirement would have to change, and by how much. That choice belongs to the user.

## Not covered

Metal tunnels, slow curves, interference from other radios, clock drift, battery discharge over time, position accuracy.

## Changes after the first trial runs

Made on 2026-12-24, before the recorded run:

* Added relays held 0.3 m from the wall, because the distance from the wall changed the number of relays more than the radio did.
* Added the placing rule "hears one relay, 15 dB".
* Added network scenarios in which every link becomes 10 dB worse after the relays are placed, because a relay placed with 10 dB of margin lost almost no alarm and the scenarios could not tell the candidates apart.
* Alarms of people who hear each other travel in one message. Without this, three alarms at the same time collide.

Made on 2026-12-24, after the placing step of run 001 (run `mesh-simulation-002` repeats that step):

* Coverage looked for relays only within 600 m, less than the longest links. The limit is now 2500 m. The coverage values of run 001 are wrong in wide or smooth tunnels and are not used.
* Added two combinations in rock: relays 0.3 m from the wall with the rule "hears one relay", and with 2.4 GHz at 20 dBm.

Made on 2026-12-24, after the user raised the limit to 75 relays in rough rock ([decision 0002](../decisions/0002-relay-limit-in-rough-rock.md)):

* Run `mesh-simulation-003` repeats the network step with up to 75 relays, 0.3 m from the wall, because a longer chain takes more time. Same candidates, seeds and limits.
