# 0017: relays say "take me" only after the team has started the way back

* **Status:** proposed on 2026-12-27, waits for the user
* **Details:** [sensors and user experience, section 6](../plans/sensors-and-user-experience.md#6-coming-back)

## Context

Today the last relay shows *collect me* whenever the team is near. That is also true on the way in, just after it has been placed, and during an evacuation.

## Options

| | Gain | Cost |
|---|---|---|
| As today | Nothing to press | A wrong signal at every relay placed, and relays collected during an evacuation |
| The relay guesses from who comes and who goes | Nothing to press | It can be wrong when the team stops or somebody goes back for a moment |
| **A switch, on any worn device or at the entrance** | Always clear. One free bit in the header | Somebody has to choose it once. If nobody does, relays stay dark and the display suggests it |

## Choice

The switch. Never during an evacuation or an alarm.
