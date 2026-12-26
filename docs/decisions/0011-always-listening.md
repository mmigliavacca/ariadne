# 0011: every node listens all the time, for now

* **Status:** decided by the user on 2026-12-26. Listening only when needed stays an option
* **Details:** [listening-001](../experiments/listening-001.md)

## Context

A receiver that is off saves battery, and every node knows from the map who speaks when. The user asked for the risks, chose to keep it as an option, and asked for its effect on the messages.

## Options

| | Gain | Cost |
|---|---|---|
| **All the time** | Hears every message it can. Nothing to get wrong | An ordinary relay lasts 133 h with an old cell in the cold, a worn device 41 h |
| Nodes one or two steps away | An ordinary relay lasts 326 h | Loses 2 % of the alarms with 10 people when a relay stops, and 92 % when two in a row stop |
| Nodes up to 4 steps away, and all the time near people or when a neighbour is missing | An ordinary relay lasts 303 h, and no alarm is lost or late in the simulation | More rules. Nothing gained for the devices with the shortest life |

## Choice

All the time. The shortest life is already over HW-01 and HW-02. If a longer mission is ever needed, the third option is the one to use, not the second.
