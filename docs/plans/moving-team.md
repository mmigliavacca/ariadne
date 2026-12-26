# Plan: a team that walks ahead of the map

## Question

People walk, so the relay they are nearest to changes, and the entrance updates the map some rounds later. [listening-001](../experiments/listening-001.md) found that with the *whole* team one relay ahead of the map, 99 % of the alarms take 13.9 s, over PER-01. That case was imposed, not simulated from a walk. How often does it really happen, and which rule makes it harmless?

## Rules compared

| Rule | What changes |
|---|---|
| 6 dB for 3 rounds | Nothing: the rule of the protocol. A person moves when another relay is heard better by 6 dB for 3 rounds |
| 3 dB for 1 round | The same rule, quicker |
| New relay takes the people | When a relay enters after the last one, the people of the last one move to it in the same change |
| One relay ahead | People are put in the map after the relay beyond the one they are nearest to, if there is one |
| One ahead, and new relay takes the people | Both |
| People speak first | In the turns of a relay, its people speak before the relays beyond it, not after |

The quicker rules shorten the delay. The last three make a late map cost less: a person who speaks *before* the relay that really hears them loses nothing, and a person who speaks *after* it waits for the next round.

## Model

`simulation/moving_team.py`, LoRa at 2.4 GHz, 30 rock tunnels of 10 cm of roughness, 3 places in each: near the entrance, halfway, and at the end of the route. All rules meet the same tunnels and the same walks.

* The team walks at 1 m/s, one person every 8 m, past two relays. Only the second stretch counts, so that the map starts from a usual state. The team is placing relays, walking in along relays already there, or walking out.
* Shadowing changes every 5 m of walk, bodies block the signal, and fading changes in every turn, as in [collecting-radio-001](../experiments/collecting-radio-001.md).
* The entrance uses only the links that reached it, announces a change for 2 rounds, and makes one change at a time. A new relay asks in the free turn, and comes before a move of people.
* Every person presses the alarm once in each round, at a random time.
* Harder cases: a relay lost that stays in the map, the last relay lost, links 10 dB worse, 4 people.

## Metrics

* Share of the time with the map behind: for a person, and for the whole team together.
* Latency of the alarms (PER-01), also only for the people whose map is behind.
* Share of the messages that reach the entrance in their round, on which the statuses depend (PER-06).
* Changes of the map in a walk.

## Changes during the work

* One relay ahead was the best in `moving-team-001`, so `moving-team-002` checked it in the full network of [listening](listening.md), with three alarms and a lost relay. There it was worse in a few tunnels.
* A further rule was added: the farther of the two relays heard best (runs 003 to 007), and the nearest relay was run again in the full network after a correction of the turns (008).

## What settles it

If alarms stay within 10 s at the 99th percentile with the rule of today, in every case, the late map is not a danger, and the 13.9 s is only a limit case. A new rule is then worth it only if it brings more messages in their round, without slower alarms and without a longer message.

## Not covered

* Every node learns a change in time, and any message carries what its sender knows of every person. With more than three alarms at once this is optimistic, because a message has room for three.
* Requests for a relay always arrive at the first attempt.
* Junctions, and relays placed between two others.
