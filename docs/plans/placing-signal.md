# Plan: when to tell the team to place a relay

Runs `placing-signal-*`. Written on 2026-12-27, before the runs.

## Question

So far relays are placed by [`place_relays`](../../simulation/mesh.py), which knows the signal at every position and picks the last good one. A real team knows only what its devices have heard, while people walk and their bodies block the signal.

1. Which device should measure the signal: the one worn on the chest, or the next relay, already switched on and carried on the back of the last person?
2. How low must the measured signal fall before the device says *place a relay now*?
3. How often is the first spot good, how far does the team walk back when it is not, and how many more relays are used than with perfect knowledge?

## Model

The 100 random rock tunnels of `hundred-relays-002`, with LoRa at 2.4 GHz, 10 cm of roughness and one corner every km.

* **The last person in line places the relays,** so nobody stands between them and the relays already placed ([mesh-simulation-001](../experiments/mesh-simulation-001.md#3-people)). They walk at 1 m/s.
* **What is heard.** In each round the last two relays speak twice each. Every message gets fast fading and may be lost. A lost message counts as a margin of -10 dB.
* **On the chest,** the wearer blocks the relays behind, 7.5 dB on average, and the shadow changes every 5 m or so. **On the back** nothing is in the way.
* **Slow fading where people walk** is drawn apart from the one where the relay is left, because the antennas are not in the same place. This is the worst case for a measure taken while walking.
* **Estimate.** The average of the last seconds, one round at least, plus the known average difference between a carried device and a relay on its stand. The weaker of the last two relays counts, because a new relay must hear both ([PER-10](../requirements.md#performance)).
* **Three levels:** *go on*, *get ready* 6 dB before the limit, *place now* at the limit.
* **At the spot** the relay listens for a round and turns green if it hears both relays with 10 dB of margin. If not, the person goes back 5 m and tries again. The last chance is right next to the last relay, as `place_relays` does before a corner. If two relays are already together there, the relay is left where it hears only the last one, and counted.

## Cases

Chest or back, limit at 4, 7, 10, 13 and 16 dB, average of 5, 10 or 20 s. Every case meets the same tunnels.

## Metrics

Relays needed for 10 km, relays green at the first try, distance walked back, time spent for each relay after the signal, relays that hear only one other, distance between *get ready* and *place now*, and rounds in which the last person hears no relay.

## What settles it

The case that needs few relays (HW-04) with most of them green at the first try. FUN-07 asks for 10 s for each relay. A case with more than 5 % more relays left with one link than perfect knowledge is rejected.

## Not covered

Slow curves and 45° bends, interference, moving the relay by a few centimetres to leave a fade, people who stop.
