# Plan: how old the news of a node may be

## Question

A node speaks only if it has heard news of the entrance from the last 3 rounds. [moving-team-001](../experiments/moving-team-001.md#two-errors-found-on-the-way) found a person with a path who never spoke, so their alarm never arrived: their only link is a teammate who speaks after them, and their news is 3 rounds old in each of their turns. How often does it happen, and what solves it?

## Options

| Option | Effect |
|---|---|
| News good for 3 rounds | The rule of today |
| News good for 4, 5 or 6 rounds | The person speaks. But a change of the map must be announced for one round less than that, so that a node that missed it is silent by then. Each change takes 1, 2 or 3 rounds more |

The limit can't go without the announcements: the whole point of the rule is that no node speaks with a map that has changed.

## Runs

* `news-age-001`: `news_age.py simulation/news_age.json OUT`. The full network standing still, LoRa at 2.4 GHz, 30 rock tunnels with 20 trials each, people placed in the map with [decision 0012](../decisions/0012-farther-of-two-relays.md), clocks of 40 ppm. After 8 rounds the relays stop, and in that round **every** person presses the alarm once, to have more cases. 22 more rounds follow. All options meet the same networks and the same draws.
* `news-age-002`: `moving_team.py simulation/news_age_moving.json OUT`. The team walks, and changes of the map take longer to apply.
* `news-age-003` to `005`: ns-3 and collecting, with the value chosen.
* The part cut off, the temporary head and the return: the logic checks of `test_node.py` and `test_turns.py`, with the new value.

## Metrics

* Alarms with a path that do not arrive in 30 s, or never.
* People with a path who are silent for at least half of the rounds.
* 99th percentile of the alarms (PER-01), and share of messages that reach the entrance in their round.
* Messages that overlap, because a clock drifts for longer.

## What settles it

The smallest value with no alarm with a path lost, if it does not make the other alarms slower than PER-01 while the team walks, and does not make messages overlap.

## Not covered

With 10 or more alarms at once a message has no room for all of their statuses, but each alarm is one bit in every message, so the simulation is right for the arrival of the alarm, not of its details.
