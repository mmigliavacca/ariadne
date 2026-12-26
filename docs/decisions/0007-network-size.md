# 0007: up to 100 relays and 12 people

* **Status:** decided by the user on 2026-12-26. It replaces the limit of 75 relays of [0002](0002-relay-limit-in-rough-rock.md) and [0003](0003-shorter-route-in-rougher-rock.md)
* **Evidence:** [hundred-relays-001](../experiments/hundred-relays-001.md)

## Context

The messages carry one bit for each device. The number of devices sets their length, and with it the length of a round. The user first confirmed 75 relays and 12 people, then asked what 100 or 256 would cost.

## Options

| Option | One bit for each device | Cost |
|---|---|---|
| 75 relays and 12 people | 11 B | In rock with 10 cm of roughness the route is shorter than 10 km |
| **100 relays and 12 people** | 15 B | Longer rounds, up to 6 kg of relays for each person in a team of 2 |
| Up to 256 devices | 32 B, or a length that adapts to the kit | Rounds more than twice as long with all of them placed. The map no longer fits in one message, and the turn no longer fits in one byte |

## Choice

100 relays, spares included, and 12 people. The spare path stays required everywhere.

A limit up to 256 devices, with messages that adapt to the size of the kit, is only a possible extension. It needs a new version of the protocol and of the firmware, not new hardware.
