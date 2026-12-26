# Plan: battery life with one cell, and time to collect a relay

Runs `battery-001` and `collecting-001`. Written on 2026-12-24, before the runs.

## Questions (asked by the user)

1. How long do a relay and a worn device last with one 18650 cell?
2. On the way back only the last relay of the network can be collected. How long does a relay take to signal that it is the last?

## Battery

`simulation/battery.py` takes the turns from the real map of the network, so the airtime of each node is the one of the protocol. Power is the sum of radio, amplifier, controller, lights and sensors, divided by the efficiency of the voltage converter.

* **Listening.** All the time, as the protocol assumes today, or only in the turns of the nodes one or two steps away, with 1.5 ms before and after, and in the free turn.
* **Nodes.** An ordinary relay, the relay with the whole team attached, a relay cut off from the entrance, a worn device.
* **Cell.** New at room temperature, new in the cold, and old in the cold.
* **What settles it.** HW-01 (12 h), HW-02 (24 h) and HW-08 (0.35 W), in the worst case.

## Collecting

The rules in the protocol leave a gap. People count as nodes after the relay they are attached to. A relay with the team standing next to it is the one they hear best, so they stay attached to it and it never becomes the last. Two procedures are compared in `simulation/collecting.py`, with the nodes of `node.py`, each deciding alone:

* **Two changes.** With today's changes only: the people are moved to the relay before, then the relay is removed. The relay before signals when the second change applies.
* **One change.** Removing a relay also moves its people to the relay before it. The relay before signals as soon as it hears the announcement, which can't be withdrawn.

A whole network of 75 relays is collected one relay at a time, with 4 and 10 people, with LoRa at 2.4 GHz and FSK at 869.5 MHz (with the 8 % wait), and 0 %, 10 % and 30 % of the messages lost at random on each link. The button is pressed at a random time.

* **Metric.** Time from the button on one relay to the signal on the next one: median, 99th percentile, maximum, by relays left.
* **What settles it.** The signal must be ready before the team reaches the next relay. Relays are 130 m apart on average in the longest network, so 130 s at 1 m/s. At 40 m, the shortest spacing reported by cave rescue teams, 40 s.
* **Safety.** A relay must not signal while a person still depends on it, or while another relay after it is online.

This is logic with random losses, not radio propagation.
