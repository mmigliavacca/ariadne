# 0016: the worn device says when to place a relay, the relay says where

* **Status:** proposed on 2026-12-27, waits for the user
* **Details:** [placing-signal-001](../experiments/placing-signal-001.md)

## Context

A relay must hear the last two with 10 dB of margin. While walking, the device on the chest hears them through the body of the wearer, and the signal changes at every step.

## Options

| | Gain | Cost |
|---|---|---|
| A relay every fixed distance | No measurement | The signal changes too much with walls and corners: too many relays, or gaps |
| Only the relay says it, carried switched on on the back | 5 % fewer relays | The person has nothing on the display, and the relay must hang outside the bag |
| **The worn device calls at 7 dB, then the relay turns green or amber** | 73 relays in the median tunnel, 11 minutes lost over 10 km | 11 % more relays than with perfect knowledge. In half of the cases a few steps back |
| The same at 4 dB | 68 relays | 17 minutes. Only one relay in three is green at the first try |

## Choice

The third, with 4 dB as a setting for when relays may run out.
