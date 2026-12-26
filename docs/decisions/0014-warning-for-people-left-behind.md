# 0014: a warning for people left behind while collecting

* **Status:** accepted by the user on 2026-12-26
* **Details:** [mesh-protocol, section 7](../plans/mesh-protocol.md#somebody-stays-behind) and [left-behind-001](../experiments/left-behind-001.md)

## Context

While the team carries a relay to the next one, somebody who stays behind can lose the link, and their alarm would not arrive. The relay does not always notice.

## Options

| | Gain | Cost |
|---|---|---|
| No warning | Nobody is stopped | When somebody stops, 8.7 % of the time without a path, up to 238 s in a row |
| **A warning on every worn device, and those ahead stop** | 2.3 % of the time, up to 73 s in a row. No bytes in the messages | A team of 10 that walks together is stopped for 6.2 s on average for each relay collected, 0.6 s with 4 people |

Simulated in 30 rock tunnels.

## Choice

The warning. It helps little when somebody follows 100 m behind (from 3.2 % to 2.7 %), because the link is lost all at once at a corner. So the team should still walk together.
