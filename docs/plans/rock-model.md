# Plan: a better radio model for rough rock

Runs `rock-model-001` and `mesh-simulation-004`. Trial runs came first, to learn what openEMS can compute on 4 CPU cores and to build the fast model. The recorded runs come after this plan.

## Why

In [mesh-simulation-001](../experiments/mesh-simulation-001.md) the loss in rock comes from two correction terms fitted to four mines 3.0 m to 6.1 m wide, and stretched to 1.5 m. The typical error is a factor of 1.8 at 915 MHz. The relay counts, and the limit of 75 relays, depend on it. No tunnel is available for measurements.

## Questions

1. How does the loss caused by rough walls grow when the tunnel gets narrower?
2. Which roughness explains the losses measured in the four mines, and is it believable?
3. What loss does that roughness give at 1.5 m × 2.0 m, at 869.5 MHz, 1.9 GHz and 2.4 GHz?
4. Do the relay counts and the proposed radio change?
5. Is Sionna RT reliable in a tunnel this narrow?

## Method

| Step | Tool | Check |
|---|---|---|
| Smooth walls | openEMS, full-wave | Loss of the lowest mode from theory, and the concrete tunnel measured by NIOSH |
| Rough walls, short sections | openEMS on two facing walls at 869.5 MHz and 2.44 GHz, and on a complete tunnel at 869.5 MHz | None published. It is the reference for the next step |
| Rough walls, long sections and many cases | Fast model that follows the modes of the local width (`simulation/rough_slab.py`) | openEMS on the same walls |
| Roughness of real rock | Fast model fitted to the four mines | Each mine predicted from the other three. Fitted roughness compared with the described one |
| Smooth and rough tunnels, long | Sionna RT | Mode theory, measured concrete tunnel, and the fast model |
| Relays | Mesh simulator with the new loss | Same scenarios, seeds and candidates as before |

Walls are random surfaces with a Gaussian height distribution and correlation. Two numbers describe them: RMS height, and correlation length along the wall. Rock has relative permittivity 8.9 and conductivity 0.15 S/m, as before.

## Metrics

Loss far from the antennas in dB per 100 m, and the ones in [metrics](../metrics.md).

## What settles it

* The fast model is accepted if it stays within 20 % of openEMS on the same walls.
* The new rock model replaces the old one if it predicts a mine left out of the fit at least as well, **and** its roughness agrees with what was described in the mines.
* Sionna RT is accepted for straight tunnels if it stays within 20 % of the measured loss in concrete at 915 MHz and 2.45 GHz.
* If 90 % of the simulated tunnels no longer fit in 75 relays, the limit of [decision 0002](../decisions/0002-relay-limit-in-rough-rock.md) goes back to the user.

## Not covered

Clock errors in the repetition of alarms. Bends, unless Sionna RT passes the check on straight tunnels. Metal mesh or rails.

## Changes during the work

Made on 2026-12-24, before the recorded runs:

* The source of the corner losses was read again. The values used in the first simulation came from the columns at 5.8 GHz, not from those at 915 MHz and 2450 MHz. The new mesh run uses the right ones, for vertical antennas.
* Added the loss of a 90° junction with openEMS (two dimensions, seen from above) as an independent check of the corrected values.
