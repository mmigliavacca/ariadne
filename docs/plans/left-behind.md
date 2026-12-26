# Plan: somebody stays behind while the relays are collected

The user asked for this warning on 2026-12-26. Radio: LoRa at 2.4 GHz alone.

## Question

While the team carries a relay to the next one, somebody can stay behind and lose the link. [Collecting-radio-001](../experiments/collecting-radio-001.md) found this for 7 % of the walk of a person 100 m behind, almost always around a corner and then for the whole stretch. Can the devices warn in time, and does it help?

## The rule tried

* **When.** Each worn device knows who hears whom, because everybody sends their links in every message. It warns when somebody has no strong chain of links, from person to person, to its wearer or to a relay that is on. This must last 2 rounds, and at least 2 s. It stops in the same way.
* **What people do.** Those ahead stop, within 5 s. Those behind go on and close up. If the missing person is not heard at all for 3 rounds, those ahead go back until somebody hears them again.
* **Not where there is no link.** If those ahead have no news from the entrance themselves, they go on until they do. A first version stopped the team in such a place for good.
* **The button.** If the team is together and the devices still warn, somebody presses a button and the team goes on. The first version could stop 10 people standing around a corner for good.

## Scenarios

30 rock tunnels, one relay in eight, 10 cm of roughness. The team is 8 m apart.

| Case | Last person |
|---|---|
| Stops | Does not move when the team leaves |
| Half speed | 0.5 m/s instead of 1 m/s |
| 100 m behind | Same speed, from 92 m behind their place |
| Together, 4 and 10 people | Nobody stays behind: every warning is a false one |

Rules: no warning, and a strong link of 10, 15 or 20 dB. Same tunnels and random draws for each.

The shadows now change with the distance walked, over about 5 m, and not all at once in each round. 5 m is an assumption, the step of the tunnel model. A person reports only links heard in the last 2 rounds.

## Metrics

* Legs in which the last person has no path to the entrance for more than 10 s, share of the time without a path, and the longest time in a row.
* Whether the warning comes before the loss.
* Legs with a warning, and seconds in which the team stands still.

## What settles the question

The value that cuts the time without a path at least by half in the *stops* and *100 m behind* cases, and stops a team that is together for less than 5 s in a leg on average.
