# 0009: three shorter statuses in each message

* **Status:** proposed on 2026-12-26, used in the protocol, easy to change
* **Details:** [statuses-001](../experiments/statuses-001.md)

## Context

With 100 relays and 10 people each status came every 29 s, against 30 s of PER-05. One lost status broke the limit.

## Options

| | Gain | Cost |
|---|---|---|
| Two of 32 B in turn, as before | Shortest messages | No margin |
| The entrance names who sends next | None: older statuses in every case simulated | 1 B to 2 B, and more logic |
| **Three of 24 B in turn** | At most 24 s between two, and no new logic | 99 % of alarms within 9.2 s instead of 8.8 s. One free byte left in the status |
| Four of 24 B | At most 20 s | Every round 11 % longer, alarms too |

## Choice

Three of 24 B in turn. Time and sequence number leave the status, because the round in the header gives both. The temperature takes 1 B.

## When to look at it again

If a sensor needs more than the free byte, or if real links are much worse than simulated.
