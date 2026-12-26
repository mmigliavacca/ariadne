# 0003: 75 relays and a shorter route in rougher rock

* **Status:** decided by the user on 2026-12-24
* **Updated by** [decision 0005](0005-one-band.md): with one band the routes below become 7.7, 5.3 and 3.7 km
* **Limit replaced by** [decision 0007](0007-network-size.md): 100 relays
* **Evidence:** [rock-model-001](../experiments/rock-model-001.md)

## Context

[Decision 0002](0002-relay-limit-in-rough-rock.md) set 75 relays for 10 km in rough rock. The better rock model shows that this covers 90 % of the simulated tunnels only up to a wall roughness of about 8 cm RMS.

## Options

At 10 cm RMS, with 869.5 MHz and 2.4 GHz together and relays 0.3 m from the wall:

| Option | Gain | Cost |
|---|---|---|
| **75 relays, shorter route** | One relay can be lost everywhere. 4.5 kg per person in a team of 2 | 8 km guaranteed instead of 10 km |
| Up to 95 relays | 10 km in about 90 % of the tunnels, and one relay can be lost | 5.7 kg per person in a team of 2. Not enough at 12.5 cm, which needs 131 |
| 75 relays, spare path only in part | 10 km in every simulated tunnel | In some places one lost relay cuts the team off |

## Choice

At most 75 relays, with a spare path everywhere. In rougher rock the guaranteed route is shorter. With 75 relays, 90 % of the simulated tunnels reach at least:

| Roughness, RMS | Route |
|---|---|
| Up to about 8 cm | 10 km |
| 10 cm | 8.0 km |
| 12.5 cm | 5.7 km |
| 15 cm | 4.2 km |

## Reasons

Alarms come before distance, and the limit can be reviewed after the walls of a typical tunnel have been measured.

## What could change this

* The roughness of a typical tunnel, not known yet.
* Bends of less than 90°, not simulated, which shorten the route.
