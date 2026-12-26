# 0002: Up to 75 relays in rough rock

* **Status:** decided by the user on 2026-12-24
* **Limit replaced by** [decision 0007](0007-network-size.md): 100 relays
* **Evidence:** [mesh-simulation-001](../experiments/mesh-simulation-001.md)

## Context

The limit was 50 relays on 10 km (HW-04), and the network must survive the loss of any relay (PER-10). The simulation finds that both fit in smooth concrete, but not in rough rock.

## Options

With 869.5 MHz and 2.4 GHz together, and relays 0.3 m from the wall:

| Option | Gain | Cost |
|---|---|---|
| **Up to 75 relays in rough rock** | 10 km in 90 % of the simulated tunnels, and one relay can be lost | 9 kg in total, 4.5 kg per person in a team of 2 |
| 50 relays, shorter route | No extra weight, one relay can be lost | 6.5 km or more in 90 % of the tunnels |
| 50 relays, spare path only in part | 10 km in every simulated tunnel | One lost relay can cut the team off where there is no spare |

## Choice

Up to 75 relays in rough rock. The limit stays at 50 elsewhere.

## Reasons

It was the only option on the card that keeps both the 10 km and the alarms after a failure.

## What could change this

* **Rougher rock.** After this decision, [rock-model-001](../experiments/rock-model-001.md) found that 75 relays cover 10 km in 90 % of the simulated tunnels only up to a roughness of about 8 cm RMS. At 10 cm, 90 % of the tunnels need 93 relays, or 75 relays reach 8 km. For rougher rock see [decision 0003](0003-shorter-route-in-rougher-rock.md).
* The counts in rock are estimates. A measurement in a real tunnel can raise or lower them.
* They need the antenna 0.3 m from the wall. At 0.1 m, 90 % of the tunnels need 105 to 107 relays.
