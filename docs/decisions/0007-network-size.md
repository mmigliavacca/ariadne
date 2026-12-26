# 0007: up to 75 relays and 12 people

* **Status:** decided by the user on 2026-12-26
* **Evidence:** [mesh-protocol](../plans/mesh-protocol.md)

## Context

The messages carry one bit for each device. The number of devices sets their length, and with it the length of a round.

## Options

* **75 relays, spares included, and 12 people:** with the entrance, 88 bits, 11 B in each message.
* More devices: longer messages and slower alarms.

## Choice

75 relays and 12 people. It covers the limit of 75 relays of [decision 0002](0002-relay-limit-in-rough-rock.md) and the largest team of 10, with 2 numbers to spare.
